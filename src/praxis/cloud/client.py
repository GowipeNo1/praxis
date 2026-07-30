"""Client transport for the cloud gateway (ADR-0006), stdlib-only.

Used by the praxis-cli `push` / `pull` / `connect --remote` commands. The push
payload is ONLY the sealed artifact (claims/graph/skills/manifest) — never the
raw repo. `push` deletes the local brain on confirmed upload (transient-local:
the brain is a reproducible derivative, never precious state) — where *confirmed*
means hash-matched and read back verified, not merely "the POST returned 200"
(S-R9); `connect --remote` serves straight from the gateway and materializes
nothing on the employee's disk.
"""
from __future__ import annotations

import io
import json
import shutil
import sys
import tarfile
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, Optional

from praxis.brain.artifact import load_artifact, _collect_hashable_files, MANIFEST_FILE
from praxis.errors import BrainError


class CloudError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(f"{status}: {message}")
        self.status = status


# ── packaging: brain_dir -> sealed tarball (artifact files only) ─────────────────

def pack_dir(brain_dir: Path) -> bytes:
    """Tar the on-disk artifact: manifest.json + every hashable file, .git excluded.

    Byte-preserving, so `load_artifact(verify=True)` re-checks the ADR-0003 seal
    after transport. Member names are relative posix paths — no absolute/traversal.
    """
    brain_dir = Path(brain_dir)
    files: Dict[str, bytes] = dict(_collect_hashable_files(brain_dir))
    manifest = brain_dir / MANIFEST_FILE
    if not manifest.exists():
        raise BrainError(f"No brain artifact at {brain_dir}. Run `praxis build` first.")
    files[MANIFEST_FILE] = manifest.read_bytes()

    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as tar:
        for name in sorted(files):
            info = tarfile.TarInfo(name=name)
            info.size = len(files[name])
            info.mtime = 0
            tar.addfile(info, io.BytesIO(files[name]))
    return out.getvalue()


def _unpack(tar_bytes: bytes, dest: Path) -> None:
    # The "data" extraction filter blocks path traversal and absolute paths in a
    # server-supplied archive. It is stdlib from 3.12, backported to 3.10.12 /
    # 3.11.4 — but `requires-python` allows earlier patch releases, where
    # extracting without it would be unsafe. Fail closed rather than silently
    # dropping the guard.
    if not hasattr(tarfile, "data_filter"):
        raise BrainError(
            "This Python is missing the tarfile safe-extraction filter "
            f"(have {sys.version.split()[0]}). Upgrade to 3.10.12+, 3.11.4+, or 3.12+ to pull a brain."
        )
    # Created only after the guard passes — a refused extraction leaves no trace.
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tar:
        tar.extractall(dest, filter="data")


# ── HTTP ─────────────────────────────────────────────────────────────────────────

def _request(method: str, url: str, token: Optional[str], *,
             body: Optional[bytes] = None, content_type: Optional[str] = None) -> bytes:
    headers = {}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        # The error body is server-controlled and lands in the terminal (and any
        # scrollback/log around it). A gateway that echoes the request — hostile
        # or merely over-verbose — would print our bearer token verbatim. Scrub it
        # here, the one place every operation's HTTP errors pass through.
        if token:
            detail = detail.replace(token, "***")
        raise CloudError(exc.code, detail) from None


# ── operations ─────────────────────────────────────────────────────────────────

def authenticate(base_url: str, github_token: str) -> Dict:
    """Exchange a GitHub user token for a praxis session token (ADR-0007).
    Returns {session_token, login, github_id}; persist the token in cloud config."""
    raw = _request("POST", f"{base_url}/auth/github", None,
                   body=json.dumps({"github_token": github_token}).encode("utf-8"),
                   content_type="application/json")
    return json.loads(raw)


def provision_workspace(base_url: str, session_token: str, name: Optional[str] = None) -> str:
    """Provision (or return the existing) workspace under the caller's own login.
    Idempotent; the only place a workspace is created. Returns the workspace_id."""
    raw = _request("POST", f"{base_url}/workspace", session_token,
                   body=json.dumps({"name": name}).encode("utf-8"),
                   content_type="application/json")
    return json.loads(raw)["workspace_id"]


def add_member(base_url: str, session_token: str, workspace_id: str, *,
               login: Optional[str] = None, github_id: Optional[str] = None) -> Dict:
    """Grant another GitHub user read access to a workspace you own (ADR-0007). The
    member can then serve/pull the certified brain but never push. Returns the
    gateway's {workspace_id, github_id, added}."""
    body: Dict = {"workspace_id": workspace_id}
    if github_id is not None:
        body["github_id"] = str(github_id)
    elif login is not None:
        body["login"] = login
    else:
        raise ValueError("add_member needs a login or github_id")
    raw = _request("POST", f"{base_url}/workspace/members", session_token,
                   body=json.dumps(body).encode("utf-8"), content_type="application/json")
    return json.loads(raw)


def list_members(base_url: str, session_token: str, workspace_id: str) -> Dict:
    """Who has read access to a workspace you own (S-M2). Owner-only: a member
    sees 403. Returns {workspace_id, owner, members: [github_id, ...]}."""
    ws = urllib.parse.quote(workspace_id, safe="")  # a stray '&' must not split the query
    raw = _request("GET", f"{base_url}/workspace/members?workspace_id={ws}", session_token)
    return json.loads(raw)


def remove_member(base_url: str, session_token: str, workspace_id: str, *,
                  login: Optional[str] = None, github_id: Optional[str] = None) -> Dict:
    """Withdraw read access (S-M2). Takes effect on the member's next request —
    authz is evaluated per request, not baked into their session token. Returns
    the gateway's {workspace_id, github_id, removed}."""
    body: Dict = {"workspace_id": workspace_id}
    if github_id is not None:
        body["github_id"] = str(github_id)
    elif login is not None:
        body["login"] = login
    else:
        raise ValueError("remove_member needs a login or github_id")
    raw = _request("DELETE", f"{base_url}/workspace/members", session_token,
                   body=json.dumps(body).encode("utf-8"), content_type="application/json")
    return json.loads(raw)


def push_bytes(tar_bytes: bytes, base_url: str, token: Optional[str], *, workspace_id: str) -> str:
    raw = _request("POST", f"{base_url}/push?workspace_id={workspace_id}", token,
                   body=tar_bytes, content_type="application/octet-stream")
    return json.loads(raw)["brain_hash"]


def _manifest(brain_dir: Path) -> Dict:
    return json.loads((Path(brain_dir) / MANIFEST_FILE).read_text(encoding="utf-8"))


def manifest_brain_hash(brain_dir: Path) -> str:
    return _manifest(brain_dir).get("brainHash", "")


def manifest_workspace_id(brain_dir: Path) -> str:
    return _manifest(brain_dir).get("workspace", {}).get("id", "")


def push(brain_dir: Path, base_url: str, token: Optional[str], *,
         workspace_id: str, delete_after: bool = True) -> str:
    """Pack + upload the sealed brain, then remove the local dir (transient-local,
    ADR-0006 §6). Returns the brain_hash.

    §6 authorises deletion only after a **confirmed** push. A POST returning JSON
    is not confirmation: it proves nothing about what the gateway stored, and the
    local copy is the only one. Confirmed here means the returned hash is ours AND
    the artifact reads back from the gateway and re-passes the ADR-0003 seal.
    Anything short of that keeps the local brain and raises.
    """
    brain_dir = Path(brain_dir)
    local_hash = manifest_brain_hash(brain_dir)
    brain_hash = push_bytes(pack_dir(brain_dir), base_url, token, workspace_id=workspace_id)

    if brain_hash != local_hash:
        raise BrainError(
            f"Gateway returned brain_hash {brain_hash[:12]}… but the local artifact is "
            f"{local_hash[:12]}… — the upload is not the brain you built. Local brain kept "
            f"at {brain_dir}."
        )
    if delete_after:
        # Read it back before removing the only copy. `pull` unpacks and runs
        # load_artifact(verify=True), so a short read, a wrong blob, or a tampered
        # one raises here — before the rmtree, never after it.
        with tempfile.TemporaryDirectory() as tmp:
            readback = pull(workspace_id, base_url, token, Path(tmp))
            if readback.manifest.brain_hash != local_hash:
                raise BrainError(
                    f"Gateway served back brain_hash {readback.manifest.brain_hash[:12]}…, "
                    f"expected {local_hash[:12]}… — local brain kept at {brain_dir}."
                )
        shutil.rmtree(brain_dir, ignore_errors=True)
    return brain_hash


def pull(workspace_id: str, base_url: str, token: Optional[str], dest: Path):
    """Download + unpack + verify the brain (explicit opt-in; not the default path)."""
    tar_bytes = _request("GET", f"{base_url}/pull?workspace_id={workspace_id}", token)
    _unpack(tar_bytes, Path(dest))
    return load_artifact(Path(dest), verify=True)


def remote_call(base_url: str, token: Optional[str], workspace_id: str, request: Dict) -> Dict:
    """Drive the cloud gateway's MCP route — `connect --remote` serves through this,
    materializing nothing on disk."""
    raw = _request("POST", f"{base_url}/mcp?workspace_id={workspace_id}", token,
                   body=json.dumps(request).encode("utf-8"), content_type="application/json")
    return json.loads(raw)
