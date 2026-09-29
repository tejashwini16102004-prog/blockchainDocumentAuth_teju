import os
from pathlib import Path


class StorageError(RuntimeError):
    """Raised when a document cannot be stored."""


class LocalStorage:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, source_path, key):
        destination = self.root / key
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(Path(source_path).read_bytes())
        return key


class S3Storage:
    def __init__(self, bucket, region=None, prefix="documents"):
        if not bucket:
            raise StorageError("CLOUD_STORAGE_BUCKET must be configured for S3 storage")

        try:
            import boto3
        except ImportError as exc:
            raise StorageError("Install boto3 to use S3 cloud storage") from exc

        self.bucket = bucket
        self.prefix = prefix.strip("/")
        self.client = boto3.client("s3", region_name=region or None)

    def save(self, source_path, key):
        object_key = f"{self.prefix}/{key}" if self.prefix else key
        try:
            self.client.upload_file(str(source_path), self.bucket, object_key)
        except Exception as exc:
            raise StorageError(f"Could not upload document to S3: {exc}") from exc
        return object_key


def create_storage(config):
    provider = config.get("CLOUD_STORAGE_PROVIDER", "local").lower()

    if provider == "s3":
        return S3Storage(
            bucket=config.get("CLOUD_STORAGE_BUCKET"),
            region=config.get("AWS_REGION"),
            prefix=config.get("CLOUD_STORAGE_PREFIX", "documents"),
        )

    if provider != "local":
        raise StorageError(f"Unsupported cloud storage provider: {provider}")

    return LocalStorage(config["UPLOAD_FOLDER"])
