from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from . import BLOB_DIR, blob_path, graphfs_uri


@dataclass(frozen=True)
class StoredBlob:
    content_hash: str
    uri: str
    size: int
    media_type: str | None
    path: Path


class BlobStore:
    """Content-addressed backing store. One hash, one copy of the bytes."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or BLOB_DIR

    def put(self, data: bytes, *, media_type: str | None = None) -> StoredBlob:
        content_hash = hashlib.sha256(data).hexdigest()
        dest = blob_path(self.root, content_hash)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            dest.write_bytes(data)
        if media_type:
            dest.with_suffix(".meta.json").write_text(
                json.dumps({"media_type": media_type, "size": len(data)})
            )
        return StoredBlob(
            content_hash=content_hash,
            uri=graphfs_uri(content_hash),
            size=len(data),
            media_type=media_type,
            path=dest,
        )

    def get(self, content_hash: str) -> StoredBlob:
        dest = blob_path(self.root, content_hash)
        if not dest.exists():
            raise FileNotFoundError(content_hash)
        media_type = None
        meta_path = dest.with_suffix(".meta.json")
        if meta_path.exists():
            media_type = json.loads(meta_path.read_text()).get("media_type")
        return StoredBlob(
            content_hash=content_hash,
            uri=graphfs_uri(content_hash),
            size=dest.stat().st_size,
            media_type=media_type,
            path=dest,
        )

    def read(self, content_hash: str) -> bytes:
        return self.get(content_hash).path.read_bytes()
