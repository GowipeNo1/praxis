"""Content-addressed blob store for sealed brain artifacts (ADR-0006).

Filesystem, single-tenant. Blobs are keyed on `brain_hash` (immutable + free
dedup + instant rollback); a per-workspace ref points at the current hash.
Multi-tenant / S3 (`boto3`, Apache-2.0) is a post-YC swap behind this same API.
"""
from __future__ import annotations

import io
import json
import os
import tarfile
import threading
from pathlib import Path

from praxis.errors import BrainError

# Decompression-bomb guards (audit fix): brains are JSONL text — the largest real
# corpus is single-digit MB, so a 2 GiB ceiling is generous headroom while bounding
# worst-case unpack (a 512 MB zeros-bomb expands ~1000x). Enforced by streaming the
# tar and aborting before the cap, not after a full scan (node-tar GHSA-23hp-3jrh-7fpw).
MAX_TAR_MEMBERS = 10_000


def max_brain_bytes() -> int:
    """Decompressed-size ceiling (env-tunable so ops can raise it per deployment)."""
    return int(os.environ.get("PRAXIS_MAX_BRAIN_BYTES", 2 * 1024**3))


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
                total = members = 0
                for m in tar:  # lazy: abort mid-stream, never scan the whole archive first
                    total += m.size
                    members += 1
                    if total > max_brain_bytes() or members > MAX_TAR_MEMBERS:
                        raise BrainError(
                            f"artifact {brain_hash[:12]}... exceeds decompressed size/member cap")
                    tar.extract(m, dest, filter="data")  # 3.12+ safe extraction (blocks traversal)
        return dest

    @staticmethod
    def _rmtree(path: Path) -> None:
        import shutil
        if path.exists():
            shutil.rmtree(path, ignore_errors=True)


class AuthStore:
    """Workspace ownership + session revocation (ADR-0007).

    Three JSON files in the SAME root as the blobs — no new database, the gateway
    stays "serverless with object state." owners.json: `workspace_id -> owner id`;
    members.json: `workspace_id -> [member github_id, ...]` (read-only sharing,
    ADR-0007); revoked.json: revoked session jtis.

    ponytail: read-through JSON, no in-process cache — single-tenant files are
    tiny; add a cache (invalidate-on-write) only if throughput ever demands it.
    ponytail: read-modify-write is thread-safe (`self._lock`) but NOT cross-process
    atomic. On one gateway process that is exact; run two instances against a shared
    store and a concurrent add can resurrect a member a concurrent remove just
    dropped (last writer wins on the whole file). Upgrade trigger: the first
    multi-instance deployment — then take a file lock here, or move authz into a
    store with real compare-and-set.
    """

    def __init__(self, root: Path):
        self.root = Path(root)
        self._owners = self.root / "owners.json"
        self._members = self.root / "members.json"
        self._revoked = self.root / "revoked.json"
        self._lock = threading.Lock()  # serialize read-modify-write under the threaded gateway

    def _load(self, path: Path) -> dict:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def _write(self, path: Path, data: dict) -> None:
        # Atomic write: a concurrent reader never sees a torn JSON file. Write to a
        # temp sibling, chmod it, then os.replace (atomic on POSIX and Windows).
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
        try:  # authorization source of truth — owner-only on POSIX (no-op on Windows)
            tmp.chmod(0o600)
        except OSError:
            pass
        os.replace(tmp, path)

    # ── ownership (provision-on-setup; first push never implicitly creates) ───
    def owner_of(self, workspace_id: str) -> str | None:
        return self._load(self._owners).get(workspace_id)

    def provision(self, workspace_id: str, github_id: str) -> tuple[str, bool]:
        """Idempotent: set the owner if unset. Returns (workspace_id, created)."""
        with self._lock:
            owners = self._load(self._owners)
            if workspace_id not in owners:
                owners[workspace_id] = str(github_id)
                self._write(self._owners, owners)
                return workspace_id, True
            return workspace_id, False

    def owns(self, github_id: str, workspace_id: str) -> bool:
        return self._load(self._owners).get(workspace_id) == str(github_id)

    # ── members (read-only sharing: B executes a skill A certified) ────────────
    def add_member(self, workspace_id: str, github_id: str) -> bool:
        """Grant read access. Idempotent; returns True if newly added. The owner is
        already a reader via `owns`, so re-adding them is a no-op."""
        with self._lock:
            members = self._load(self._members)
            ids = members.setdefault(workspace_id, [])
            if str(github_id) in ids or self.owns(github_id, workspace_id):
                return False
            ids.append(str(github_id))
            self._write(self._members, members)
            return True

    def list_members(self, workspace_id: str) -> list[str]:
        """Everyone granted read access, owner excluded (they hold it by ownership)."""
        return list(self._load(self._members).get(workspace_id, []))

    def remove_member(self, workspace_id: str, github_id: str) -> bool:
        """Withdraw read access. Idempotent; returns True if the id was a member.
        The owner is never in this list, so removing them cannot orphan a workspace."""
        with self._lock:
            members = self._load(self._members)
            ids = members.get(workspace_id, [])
            if str(github_id) not in ids:
                return False
            members[workspace_id] = [i for i in ids if i != str(github_id)]
            self._write(self._members, members)
            return True

    def is_member(self, github_id: str, workspace_id: str) -> bool:
        return str(github_id) in self._load(self._members).get(workspace_id, [])

    def can_read(self, github_id: str, workspace_id: str) -> bool:
        """Read gate (pull / mcp): owner OR a shared member. Write stays owner-only."""
        return self.owns(github_id, workspace_id) or self.is_member(github_id, workspace_id)

    # ── revocation (immediate kill despite a still-valid signature) ───────────
    def revoke(self, jti: str) -> None:
        with self._lock:
            data = self._load(self._revoked)
            data[jti] = True
            self._write(self._revoked, data)

    def is_revoked(self, jti: str) -> bool:
        return bool(self._load(self._revoked).get(jti))


def _safe(workspace_id: str) -> str:
    """Ref filename from a workspace id. Namespaced `<login>/<name>` maps `/`->`~`
    (normalized ids are `[a-z0-9-]` only, so `~` never collides); traversal and
    backslashes are rejected outright."""
    if (not workspace_id or "\\" in workspace_id or ".." in workspace_id
            or "~" in workspace_id or ":" in workspace_id
            or any(ord(c) < 32 for c in workspace_id)):
        raise BrainError(f"Invalid workspace id: {workspace_id!r}")
    return workspace_id.replace("/", "~")
