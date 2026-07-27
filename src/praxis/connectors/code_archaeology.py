"""Code-archaeology connector — mine a repo's OWN source comments for tribal
knowledge no other connector reaches (S-K1).

Customer-discovery finding (2026-07-25, Person 2): "tribal knowledge lives
partly IN CODE — variable names, commented-out code, unused endpoints, why a
resource was provisioned." GitHub/GitLab/Bitbucket threads, local_docs, and
slack_export all ingest conversation/doc *text*; none reach this. Mirrors
local_docs.ingest's shape so the rest of the pipeline is unchanged:

  ingest(repo_path, workspace, repo) -> (documents, chunks)

One chunk per mined comment (or contiguous full-line comment run), tagged
language="conversation" so the proven ConversationCompiler claims verbatim
rule-spans from it — faithfulness rides for free (ADR-0001): the extractor
only ever returns substrings of chunk.text.

v1 scope, Python only (stdlib `tokenize`, zero new dependencies — reuse ladder
rung 3). Non-Python languages are a documented gap, not silently claimed —
same pattern `compiler/providers/tree_sitter.py` already uses as an optional
Tier 2 for structure extraction; a comment-mining Tier 2 there is future work,
not this sprint.

A comment block is mined only when it's actually informative, not merely
present — two independent triggers:
  (a) it contains a rationale marker (TODO/FIXME/HACK/XXX/WARNING/NOTE, or
      this codebase's own `ponytail:` convention), word-boundary matched, or
  (b) it's a contiguous run of full-line comments mixing code-shaped lines
      with a prose line — commented-out code paired with its own explanation.
Bare commented-out code with NO adjacent rationale is noise and is skipped —
mining it would mean inventing an explanation the source never gave.
"""
from __future__ import annotations

import hashlib
import io
import re
import tokenize
import uuid
from pathlib import Path
from typing import Iterator, List, Tuple

from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.document_contract import DocumentContract

LANGUAGE = "conversation"
_NS = uuid.NAMESPACE_URL
_CODE_GLOBS = ("*.py",)
_SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache",
              "dist", "build", ".ruff_cache", "site-packages"}

_MARKERS = ("todo", "fixme", "hack", "xxx", "warning", "note", "ponytail")
_MARKER_RE = re.compile(r"\b(?:" + "|".join(_MARKERS) + r")\b", re.IGNORECASE)

# ponytail: regex heuristic for "looks like code", not a real parser — good
# enough to separate a commented-out `for i in range(3):` from prose explaining
# it; upgrade path is a tree-sitter Tier 2 alongside compiler/providers/tree_sitter.py
# if a non-Python language or a subtler case is ever needed.
_CODE_LINE_RE = re.compile(
    r"^(def |class |import |from |if |elif |else\b|for |while |try\b|except|"
    r"with |return\b|yield\b|pass$|break$|continue$|@\w)"
    r"|^[A-Za-z_][A-Za-z0-9_.\[\]\"']*\s*=\s*[^=]"   # assignment, not ==
    r"|^[A-Za-z_][A-Za-z0-9_.]*\([^)]*\)\s*:?\s*$"   # bare call / call-with-colon
)


def _checksum(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _doc_id(workspace: str, repo: str, path: str) -> str:
    return str(uuid.uuid5(_NS, f"{workspace}/{repo}/{path}"))


def _chunk_id(workspace: str, repo: str, path: str, index: int) -> str:
    return str(uuid.uuid5(_NS, f"{workspace}/{repo}/{path}/comment/{index}"))


def _iter_code_files(root: Path) -> Iterator[Path]:
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in _SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.suffix.lower() == ".py":
            yield path


def _strip_marker(line: str) -> str:
    """Comment content with the leading '#' (and one optional space) removed,
    for the code/prose/marker classification — never used as chunk text."""
    s = line.lstrip()
    if s.startswith("#"):
        s = s[1:]
    return s.lstrip()


def _looks_like_code(stripped: str) -> bool:
    return bool(_CODE_LINE_RE.match(stripped))


def _comment_runs(text: str) -> Iterator[Tuple[int, int]]:
    """Yield (start_line, end_line), 1-indexed inclusive, for each comment
    unit: an inline comment stands alone (never merged with a neighboring
    line's unrelated inline comment); a full-line comment extends the run
    while the next comment is also full-line and on the very next line."""
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenizeError, SyntaxError, IndentationError, ValueError):
        return
    lines = text.splitlines()
    comments = [t for t in tokens if t.type == tokenize.COMMENT]
    i, n = 0, len(comments)

    def is_full_line(line_no: int, col: int) -> bool:
        src = lines[line_no - 1] if 0 <= line_no - 1 < len(lines) else ""
        return src[:col].strip() == ""

    while i < n:
        line_no, col = comments[i].start
        if not is_full_line(line_no, col):
            yield line_no, line_no
            i += 1
            continue
        start = end = line_no
        i += 1
        while i < n:
            nline, ncol = comments[i].start
            if is_full_line(nline, ncol) and nline == end + 1:
                end = nline
                i += 1
            else:
                break
        yield start, end


def _is_mine_worthy(stripped_lines: List[str]) -> bool:
    if any(_MARKER_RE.search(line) for line in stripped_lines):
        return True
    has_code = any(_looks_like_code(line) for line in stripped_lines)
    has_prose = any(line.strip() and not _looks_like_code(line) for line in stripped_lines)
    return has_code and has_prose


def _mined_blocks(text: str) -> Iterator[Tuple[int, int, str]]:
    lines = text.splitlines()
    for start, end in _comment_runs(text):
        block_lines = lines[start - 1:end]
        stripped = [_strip_marker(l) for l in block_lines]
        if _is_mine_worthy(stripped):
            yield start, end, "\n".join(block_lines)


def file_to_chunks(path: Path, root: Path, workspace: str, repo: str) -> List[ChunkContract]:
    relpath = path.relative_to(root).as_posix()
    text = path.read_text(encoding="utf-8", errors="ignore")
    doc_id = _doc_id(workspace, repo, relpath)
    chunks: List[ChunkContract] = []
    for index, (start_line, end_line, block) in enumerate(_mined_blocks(text)):
        anchor = f"#L{start_line}" if end_line == start_line else f"#L{start_line}-L{end_line}"
        chunks.append(ChunkContract(
            id=_chunk_id(workspace, repo, relpath, index),
            document_id=doc_id,
            workspace=workspace,
            repository=repo,
            path=relpath,
            language=LANGUAGE,
            index=index,
            start_line=start_line,
            end_line=end_line,
            checksum=_checksum(block),
            text=block,
            metadata={
                "kind": "code_comment",
                "url": f"{relpath}{anchor}",
                "doc_path": relpath,
            },
        ))
    return chunks


def file_to_document(path: Path, root: Path, workspace: str, repo: str) -> DocumentContract:
    relpath = path.relative_to(root).as_posix()
    text = path.read_text(encoding="utf-8", errors="ignore")
    return DocumentContract(
        id=_doc_id(workspace, repo, relpath),
        workspace=workspace,
        repository=repo,
        path=relpath,
        language=LANGUAGE,
        mime_type="text/x-python",
        parser="code_archaeology",
        encoding="utf-8",
        checksum=_checksum(text),
        size=len(text.encode("utf-8")),
        modified_at="",
        text=text,
        metadata={"kind": "code_comment", "url": relpath},
    )


def ingest(
    repo_path: Path, workspace: str, repo: str
) -> Tuple[List[DocumentContract], List[ChunkContract]]:
    """Repo source comments -> (documents, chunks). Pure, offline, deterministic.

    A Document is only emitted for a file that actually yields >=1 mined chunk
    — a repo's untouched source is not tribal knowledge, and emitting one
    Document per .py file regardless would bloat the artifact with full file
    text this connector was never meant to represent."""
    root = Path(repo_path)
    documents: List[DocumentContract] = []
    chunks: List[ChunkContract] = []
    for path in _iter_code_files(root):
        file_chunks = file_to_chunks(path, root, workspace, repo)
        if file_chunks:
            documents.append(file_to_document(path, root, workspace, repo))
            chunks.extend(file_chunks)
    return documents, chunks
