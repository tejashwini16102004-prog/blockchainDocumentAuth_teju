from pathlib import Path

from storage import LocalStorage, StorageError, create_storage


def test_local_storage_saves_document_under_key(tmp_path):
    source = tmp_path / "source.pdf"
    source.write_bytes(b"document contents")

    storage = LocalStorage(tmp_path / "uploads")
    key = storage.save(source, "abc/source.pdf")

    assert key == "abc/source.pdf"
    assert (tmp_path / "uploads" / "abc" / "source.pdf").read_bytes() == b"document contents"


def test_unknown_storage_provider_is_rejected():
    try:
        create_storage({"CLOUD_STORAGE_PROVIDER": "unknown", "UPLOAD_FOLDER": "uploads"})
    except StorageError as exc:
        assert "Unsupported cloud storage provider" in str(exc)
    else:
        raise AssertionError("Expected unsupported provider to raise StorageError")
