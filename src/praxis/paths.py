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


def get_incremental_dir() -> Path:
    """Where the incremental-compilation cache lives (S-G3).

    Repo-local, never user-level: the cache is keyed to one checkout's commits,
    so it belongs beside that checkout and is disposable — deleting it costs one
    full rebuild.
    """
    env = os.environ.get("PRAXIS_INCREMENTAL_DIR")
    return Path(env) if env else Path.cwd() / ".praxis" / "incremental"


def get_config_dir() -> Path:
    """Where per-provider connector credentials live (ADR-0011 §4).

    User-level only, never repo-local: a token that landed inside a project dir
    would be one `git add` from a leak.
    """
    env = os.environ.get("PRAXIS_CONFIG_DIR")
    return Path(env) if env else Path.home() / ".praxis"
