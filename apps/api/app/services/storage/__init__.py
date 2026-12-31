from pathlib import Path
from tempfile import NamedTemporaryFile

from app.services.storage.base import StorageService, StoredObject
from app.services.storage.local_fs import LocalFilesystemStorage
from app.services.storage.s3 import S3StorageService, parse_s3_storage_path


def get_storage_service(settings) -> StorageService:
    backend = str(getattr(settings, "storage_backend", "local")).lower().strip()
    if backend == "s3":
        is_production = getattr(settings, "is_production_profile", None)
        if callable(is_production) and is_production():
            raise RuntimeError(
                "STORAGE_BACKEND=s3 is disabled in production until S3 retrieval and packaging are complete"
            )
        bucket = str(getattr(settings, "s3_bucket", "")).strip()
        if not bucket:
            raise RuntimeError("S3 storage backend selected but S3_BUCKET is empty")
        return S3StorageService(
            bucket=bucket,
            region=getattr(settings, "s3_region", None),
            endpoint_url=getattr(settings, "s3_endpoint_url", None),
        )
    return LocalFilesystemStorage(settings.storage_root)


def read_storage_bytes(settings, storage_path: str) -> bytes:
    if str(storage_path).startswith("s3://"):
        return get_storage_service(settings).get_bytes(storage_path=storage_path)
    return LocalFilesystemStorage(settings.storage_root).get_bytes(storage_path=storage_path)


def materialize_storage_path(settings, storage_path: str) -> str:
    """Return a local filesystem path, downloading S3 objects to a temp file."""
    if not str(storage_path).startswith("s3://"):
        return storage_path
    data = read_storage_bytes(settings, storage_path)
    suffix = Path(parse_s3_storage_path(storage_path)[1]).suffix
    tmp = NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(data)
    tmp.close()
    return tmp.name

