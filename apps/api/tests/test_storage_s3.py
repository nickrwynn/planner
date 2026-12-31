from __future__ import annotations

from io import BytesIO

from app.services.storage.s3 import S3StorageService, parse_s3_storage_path


class _FakeBody:
    def __init__(self, data: bytes) -> None:
        self._buf = BytesIO(data)

    def read(self) -> bytes:
        return self._buf.read()


class _FakeS3:
    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], bytes] = {}

    def put_object(self, *, Bucket: str, Key: str, Body: bytes) -> None:
        self.objects[(Bucket, Key)] = Body

    def get_object(self, *, Bucket: str, Key: str):
        return {"Body": _FakeBody(self.objects[(Bucket, Key)])}

    def delete_object(self, *, Bucket: str, Key: str) -> None:
        self.objects.pop((Bucket, Key), None)


def test_parse_s3_storage_path():
    assert parse_s3_storage_path("s3://bucket/a/b.pdf") == ("bucket", "a/b.pdf")


def test_s3_put_get_delete_round_trip(monkeypatch):
    fake = _FakeS3()
    monkeypatch.setattr("boto3.client", lambda *args, **kwargs: fake)
    storage = S3StorageService(bucket="studyflows")
    stored = storage.put_bytes(relative_path="user/file.txt", data=b"hello-s3")
    assert stored.storage_path == "s3://studyflows/user/file.txt"
    assert storage.get_bytes(storage_path=stored.storage_path) == b"hello-s3"
    storage.delete(relative_path="user/file.txt")
    assert fake.objects == {}


def test_s3_content_route_returns_object_bytes(client, db_session, monkeypatch):
    from app.models.resource import Resource
    from app.models.user import User

    user = db_session.query(User).first()
    if user is None:
        # Dev auth creates the user on first request.
        client.get("/courses")
        user = db_session.query(User).first()
    assert user is not None
    resource = Resource(
        user_id=user.id,
        title="S3 file",
        resource_type="file",
        mime_type="text/plain",
        original_filename="café.txt",
        storage_path="s3://studyflows/user/s3.txt",
    )
    db_session.add(resource)
    db_session.commit()
    db_session.refresh(resource)

    monkeypatch.setattr(
        "app.api.routes.resources.read_storage_bytes",
        lambda settings, storage_path: b"from-s3",
    )
    res = client.get(f"/resources/{resource.id}/content")
    assert res.status_code == 200
    assert res.content == b"from-s3"
    assert "filename*=UTF-8''" in res.headers.get("content-disposition", "")


def test_s3_materialize_failure_fails_indexing(db_session, monkeypatch):
    from app.indexing.pipeline import index_resource
    from app.models.resource import Resource
    from app.models.user import User

    user = User(email="s3-index@test.dev", name="S3Index")
    db_session.add(user)
    db_session.commit()
    resource = Resource(
        user_id=user.id,
        title="S3 notes",
        resource_type="file",
        mime_type="text/plain",
        original_filename="notes.txt",
        storage_path="s3://studyflows/user/notes.txt",
        parse_status="uploaded",
        ocr_status="pending",
        index_status="pending",
        lifecycle_state="uploaded",
    )
    db_session.add(resource)
    db_session.commit()

    def _boom(*_args, **_kwargs):
        raise RuntimeError("s3 download failed")

    monkeypatch.setattr("app.indexing.pipeline.materialize_storage_path", _boom)
    index_resource(db_session, resource_id=str(resource.id))
    db_session.refresh(resource)
    assert resource.parse_status == "failed"
    assert resource.index_status == "failed"
    assert resource.lifecycle_state == "failed"
    assert resource.parse_error_code == "storage_read_error"


def test_s3_pdf_materialize_failure_is_storage_error(db_session, monkeypatch):
    from app.indexing.pipeline import index_resource
    from app.models.resource import Resource
    from app.models.user import User

    user = User(email="s3-pdf@test.dev", name="S3Pdf")
    db_session.add(user)
    db_session.commit()
    resource = Resource(
        user_id=user.id,
        title="S3 PDF",
        resource_type="file",
        mime_type="application/pdf",
        original_filename="notes.pdf",
        storage_path="s3://studyflows/user/notes.pdf",
        parse_status="uploaded",
        ocr_status="pending",
        index_status="pending",
        lifecycle_state="uploaded",
    )
    db_session.add(resource)
    db_session.commit()

    def _boom(*_args, **_kwargs):
        raise RuntimeError("missing object notes.pdf")

    monkeypatch.setattr("app.indexing.pipeline.materialize_storage_path", _boom)
    index_resource(db_session, resource_id=str(resource.id))
    db_session.refresh(resource)
    assert resource.parse_error_code == "storage_read_error"


def test_storage_path_column_error_is_not_classified_as_storage_read():
    from app.indexing.pipeline import _classify_index_error

    assert (
        _classify_index_error(RuntimeError('column "storage_path" of relation "resources" does not exist'))
        == "indexing_error"
    )


def test_client_cannot_set_storage_path(client):
    created = client.post("/resources", json={"title": "Path injection", "storage_path": "s3://studyflows/other/secret.txt"})
    assert created.status_code == 200
    assert created.json()["storage_path"] in (None, "")
    patched = client.patch(f"/resources/{created.json()['id']}", json={"storage_path": "s3://studyflows/other/secret.txt"})
    assert patched.status_code == 200
    assert patched.json()["storage_path"] in (None, "")
