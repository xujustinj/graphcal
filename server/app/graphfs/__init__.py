from pathlib import Path

from ..config import GRAPHFS_DIR

BLOB_DIR = GRAPHFS_DIR / "blobs"

URI_PREFIX = "graphfs://"


def graphfs_uri(content_hash: str) -> str:
    return f"{URI_PREFIX}{content_hash}"


def parse_graphfs_uri(uri: str) -> str | None:
    if not uri.startswith(URI_PREFIX):
        return None
    content_hash = uri.removeprefix(URI_PREFIX).strip("/")
    return content_hash or None


def blob_path(root: Path, content_hash: str) -> Path:
    return root / content_hash[:2] / content_hash
