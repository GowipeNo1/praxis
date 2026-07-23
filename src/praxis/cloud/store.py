"""Content-addressed blob store for sealed brain artifacts (ADR-0006).

Filesystem, single-tenant. Blobs are keyed on `brain_hash` (immutable + free
dedup + instant rollback); a per-workspace ref points at the current hash.
Multi-tenant / S3 (`boto3`, Apache-2.0) is a post-YC swap behind this same API.
"""
from __future__ import annotations

import io
import tarfile
from pathlib import Path

from praxis.errors import BrainError


class BlobStore:
    def __init__(self, root: Path):
        self.root = Path(root)
        self._blobs = self.root / "blobs"
        self._refs = self.root / "refs"
        self._unpacked = self.root / "unpacked"

    # ── content-addressed blobs (keyed on brain_hash) ────────────────────────
    def put(self, brain_hash: str, tar_bytes: bytes) -> None:
        self._blobs.mkdir(parents=True, exist_ok=True)
        (self._blobs / f"{brain_hash}.tar.gz").write_bytes(tar_bytes)
        # a rewritten blob invalidates any prior server-side unpack
        self._rmtree(self._unpacked / brain_hash)

    def get(self, brain_hash: str) -> bytes:
        blob = self._blobs / f"{brain_hash}.tar.gz"
        if not blob.exists():
            raise BrainError(f"No brain blob for hash {brain_hash[:12]}...")
        return blob.read_bytes()

    def has(self, brain_hash: str) -> bool:
        return (self._blobs / f"{brain_hash}.tar.gz").exists()

    # ── workspace_id -> brain_hash ref (mutable pointer, instant rollback) ────
    def set_ref(self, workspace_id: str, brain_hash: str) -> None:
        self._refs.mkdir(parents=True, exist_ok=True)
        (self._refs / _safe(workspace_id)).write_text(brain_hash, encoding="utf-8")

    def get_ref(self, workspace_id: str) -> str:
        ref = self._refs / _safe(workspace_id)
        if not ref.exists():
            raise BrainError(f"No brain published for workspace {workspace_id!r}")
        return ref.read_text(encoding="utf-8").strip()

    # ── server-side materialization (the SERVER's disk, not the employee's) ──
    def materialize(self, brain_hash: str) -> Path:
        """Unpack the blob into a server-side cache dir once; return it. Idempotent."""
        dest = self._unpacked / brain_hash
        if not (dest / "manifest.json").exists():
            dest.mkdir(parents=True, exist_ok=True)
            with tarfile.open(fileobj=io.BytesIO(self.get(brain_hash)), mode="r:gz") as tar:
                tar.extractall(dest, filter="data")  # 3.12+ safe extraction (blocks traversal)
        return dest

    @staticmethod
    def _rmtree(path: Path) -> None:
        import shutil
        if path.exists():
            shutil.rmtree(path, ignore_errors=True)


def _safe(workspace_id: str) -> str:
    """Ref filename from a workspace id — reject path separators (no traversal)."""
    if not workspace_id or "/" in workspace_id or "\\" in workspace_id or ".." in workspace_id:
        raise BrainError(f"Invalid workspace id: {workspace_id!r}")
    return workspace_id
