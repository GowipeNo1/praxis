"""Where the brain artifact lives. Repo-local first, then user-level."""
from __future__ import annotations

import os
from pathlib import Path


def get_brain_dir() -> Path:
    env = os.environ.get("PRAXIS_BRAIN_DIR")
    if env:
        return Path(env)
    local = Path.cwd() / ".praxis" / "brain"
    if local.exists():
        return local
    return Path.home() / ".praxis" / "brain"
