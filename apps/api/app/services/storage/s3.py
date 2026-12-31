from __future__ import annotations

from app.services.storage.base import StoredObject, StorageService


def parse_s3_storage_path(storage_path: str) -> tuple[str, str]:
    raw = str(storage_path or "")
    if not raw.startswith("s3://"):
        raise ValueError("storage_path is not an s3:// URI")
    rest = raw[5:]
    bucket, _, key = rest.partition("/")
    if not bucket or not key:
        raise ValueError("storage_path must be s3://bucket/key")
    return bucket, key


class S3StorageService(StorageService):
    """S3-compatible storage implementation. Default deployments keep STORAGE_BACKEND=local."""

    def __init__(self, *, bucket: str, region: str | None = None, endpoint_url: str | None = None) -> None:
        self._bucket = bucket
        try:
            import boto3  # type: ignore
        except ImportError as e:
            raise RuntimeError("boto3 is required for S3 storage backend") from e
        self._client = boto3.client("s3", region_name=region, endpoint_url=endpoint_url)

    def put_bytes(self, *, relative_path: str, data: bytes) -> StoredObject:
        key = relative_path.lstrip("/")
        self._client.put_object(Bucket=self._bucket, Key=key, Body=data)
        return StoredObject(storage_path=f"s3://{self._bucket}/{key}", size_bytes=len(data))

    def get_bytes(self, *, storage_path: str) -> bytes:
        bucket, key = parse_s3_storage_path(storage_path)
        if bucket != self._bucket:
            raise ValueError("S3 bucket does not match configured S3_BUCKET")
        response = self._client.get_object(Bucket=bucket, Key=key)
        body = response["Body"].read()
        return bytes(body)

    def delete(self, *, relative_path: str) -> None:
        key = relative_path.lstrip("/")
        if key.startswith("s3://"):
            _, key = parse_s3_storage_path(key)
        self._client.delete_object(Bucket=self._bucket, Key=key)
