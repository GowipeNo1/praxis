"""ADR-0017 probe — ONE structural rule class, checked by parsing.

Rule: a function added to library code carries type annotations on every parameter
(excluding a leading ``self``/``cls``) and on its return. ADR-0001 cannot express
this — there is no verbatim string in any evidence chunk to cite; it is a property
of code *shape*.

Two halves, deliberately:

* **symbolic** — the annotation check itself, stdlib ``ast``, deterministic;
* **inferred** — whether the convention holds *here at all*, read off the file the
  def was added to. Nothing is hardcoded about which directories are "library
  code": a module whose own defs are untyped (a test module, or flask before it
  adopted type hints) has no convention to enforce, and yields no finding.

This is a probe. It is wired into no pipeline, no CLI command and no skill — see
ADR-0017's "explicitly out of scope", and `docs/SPRINTS.md` S-IN3c for what the
measurement did and did not clear.
"""

from __future__ import annotations

import ast
from typing import Optional

# Adherence at or above which the file is taken to have the convention. Chosen on
# the in-sample split alone: there, labelled violations sit in files at 0.32-1.00
# and labelled non-conventions at 0.00-0.19, so anything in (0.19, 0.32] separates
# them; 0.25 is the midpoint. The held-out split was not consulted.
CONVENTION_THRESHOLD = 0.25

# Methods whose signature is fixed by a stdlib base class, so the annotations are
# not the author's to choose. ponytail: a name list, because a snippet cannot see
# its own base class — upgrade to real base-class resolution if this ever runs
# over a whole tree instead of a diff.
FIXED_BY_BASE_CLASS = frozenset({
    "do_GET", "do_POST", "do_HEAD", "do_PUT", "do_DELETE", "do_PATCH",
    "log_message", "log_request", "log_error", "handle_one_request",
    "handle_starttag", "handle_endtag", "handle_data", "handle_startendtag",
})


def _parameters(node: ast.AST) -> list:
    a = node.args
    params = [*a.posonlyargs, *a.args, *a.kwonlyargs]
    if a.vararg:
        params.append(a.vararg)
    if a.kwarg:
        params.append(a.kwarg)
    return params


def missing_annotations(node) -> tuple[bool, bool]:
    """(any parameter unannotated, return unannotated) for one def node."""
    params = _parameters(node)
    unannotated = any(
        p.annotation is None and not (i == 0 and p.arg in ("self", "cls"))
        for i, p in enumerate(params)
    )
    return unannotated, node.returns is None


def check_definition(
    source: str,
    *,
    nested: bool,
    file_defs_total: int,
    file_defs_fully_annotated: int,
    threshold: float = CONVENTION_THRESHOLD,
) -> bool:
    """True when a reviewer enforcing this file's convention would flag the def.

    ``file_defs_*`` describe the *other* defs in the file the def was added to —
    the corpus evidence for whether the convention exists there.
    """
    try:
        node = ast.parse(source).body[0]
    except (SyntaxError, IndexError):
        return False
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    if nested:
        return False  # a local closure is not the module's API surface
    if node.name in FIXED_BY_BASE_CLASS:
        return False
    if file_defs_total <= 0:
        return False  # no evidence either way; do not invent a convention
    if file_defs_fully_annotated / file_defs_total < threshold:
        return False

    params_missing, return_missing = missing_annotations(node)
    if node.name == "__init__" and not params_missing:
        return False  # neither repo enforces `-> None` on __init__
    return params_missing or return_missing


def check_file(path, source: Optional[str] = None) -> list:
    """Every top-level/method def in one file, scored against that file's own
    adherence. Convenience for running the probe over a corpus."""
    text = source if source is not None else open(path, encoding="utf-8").read()
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    defs = [n for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    nested_names = {
        id(c) for n in defs for c in ast.walk(n)
        if c is not n and isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    findings = []
    for node in defs:
        others = [d for d in defs if d is not node]
        annotated = sum(1 for d in others if not any(missing_annotations(d)))
        if check_definition(ast.get_source_segment(text, node) or "",
                            nested=id(node) in nested_names,
                            file_defs_total=len(others),
                            file_defs_fully_annotated=annotated):
            findings.append({"path": str(path), "name": node.name, "line": node.lineno})
    return findings
