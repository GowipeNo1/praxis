"""Engine-layer exceptions. Deliberately plain — no CLI framework coupling."""
from __future__ import annotations


class PraxisError(Exception):
    """Base for all praxis errors."""


class CompilerError(PraxisError):
    """A compiler provider failed while compiling a chunk."""


class CompilerNotFoundError(PraxisError):
    """No compiler registered for the requested language/kind."""


class BrainError(PraxisError):
    """Brain artifact is missing, corrupt, or failed integrity checks."""


class ConnectError(PraxisError):
    """Connecting praxis to an agent tool failed."""
