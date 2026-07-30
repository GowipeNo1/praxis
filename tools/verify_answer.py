#!/usr/bin/env python3
"""Verify a served answer against a pinned Merkle root — standalone (S-X2).

This file deliberately imports nothing but the standard library. Copy it
anywhere; it needs no install, no network, and no access to the artifact. That
is the point: the consumer trusts the root they pinned once, and nothing else —
not the gateway, not the server that produced the answer, not this repo.

    python verify_answer.py --root <64-hex> response.json

`response.json` is the decoded result of an `ask` / `search` / `skills` /
`get_context` MCP tool call. Exit 0 iff every provable item in it verifies.

What is checked, per served claim:

  1. **Inclusion** — the sealed bytes hash into the pinned root along the given
     path (RFC 6962 leaf/node domain separation, odd nodes promoted).
  2. **Path binding** — the leaf is `claim/<id>`, so a real claim cannot be
     replayed under a different id.
  3. **Display agreement** — the human-facing fields are the sealed record's
     own values. Without this a gateway could prove one claim and print
     another.

Exit codes: 0 verified · 1 a check failed · 2 nothing verifiable in the input.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys

LEAF_PREFIX = b"\x00"
NODE_PREFIX = b"\x01"
CLAIM_LEAF_PREFIX = "claim/"


def leaf_hash(path, content):
    h = hashlib.sha256(LEAF_PREFIX)
    h.update(path.encode("utf-8"))
    h.update(b"\x00")
    h.update(content)
    return h.hexdigest()


def node_hash(left, right):
    h = hashlib.sha256(NODE_PREFIX)
    h.update(bytes.fromhex(left))
    h.update(bytes.fromhex(right))
    return h.hexdigest()


def verify_inclusion(path, content, proof, root):
    """True iff `content` at `path` is under `root`. A malformed proof is a
    False, never a traceback — a forgery must not look like a crash."""
    if not root or not isinstance(proof, list):
        return False
    try:
        current = leaf_hash(path, content)
        for step in proof:
            sibling = step["hash"]
            if step["side"] == "left":
                current = node_hash(sibling, current)
            elif step["side"] == "right":
                current = node_hash(current, sibling)
            else:
                return False
    except (AttributeError, KeyError, TypeError, ValueError):
        return False
    return current == root


# Served field -> where the same value lives in the sealed record.
_DISPLAY_FIELDS = {
    "object": ("object",),
    "subject": ("subject",),
    "predicate": ("predicate",),
    "evidence_url": ("metadata", "evidence_url"),
    "statement": ("metadata", "human_readable"),
}


def _dig(record, keys):
    for k in keys:
        if not isinstance(record, dict) or k not in record:
            return None
        record = record[k]
    return record


def check_claim(item, root):
    """`(ok, message)` for one served claim."""
    claim_id = item.get("id")
    sealed = item.get("sealed")
    if not claim_id or not sealed:
        return False, "served without an id or its sealed bytes"
    if item.get("root") != root:
        return False, f"claim {claim_id}: response root is not the pinned root"

    path = CLAIM_LEAF_PREFIX + str(claim_id)
    if not verify_inclusion(path, sealed.encode("utf-8"), item.get("merkle_path"), root):
        return False, f"claim {claim_id}: not included under the pinned root"

    try:
        record = json.loads(sealed)
    except json.JSONDecodeError:
        return False, f"claim {claim_id}: sealed bytes are not a claim record"
    if record.get("id") != claim_id:
        return False, f"claim {claim_id}: sealed record is a different claim"

    for field, keys in _DISPLAY_FIELDS.items():
        if field in item and item[field] != _dig(record, keys):
            return False, f"claim {claim_id}: served {field} differs from the sealed claim"
    return True, f"claim {claim_id}: verified"


def check_skill(response, root):
    if response.get("root") != root:
        return False, "skill: response root is not the pinned root"
    ok = verify_inclusion(
        "skills/" + response["name"], response.get("content", "").encode("utf-8"),
        response.get("merkle_path"), root,
    )
    return ok, f"skill {response['name']}: " + ("verified" if ok else "NOT included under the pinned root")


def collect(response):
    """Every provable item in an ask / search / get_context / skills payload."""
    items = []
    for key in ("evidence", "results", "claims"):
        value = response.get(key)
        if isinstance(value, list):
            items += [i for i in value if isinstance(i, dict)]
    return items


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("response", help="JSON file holding the decoded MCP tool result")
    ap.add_argument("--root", required=True, help="the Merkle root pinned out-of-band")
    ap.add_argument("-q", "--quiet", action="store_true")
    args = ap.parse_args(argv)

    with open(args.response, encoding="utf-8") as fh:
        response = json.load(fh)

    checks = [check_claim(i, args.root) for i in collect(response)]
    if "name" in response and "content" in response:
        checks.append(check_skill(response, args.root))

    if not checks:
        print("nothing verifiable in this response", file=sys.stderr)
        return 2
    failed = [msg for ok, msg in checks if not ok]
    if not args.quiet:
        for ok, msg in checks:
            print(("OK   " if ok else "FAIL ") + msg)
    if failed:
        print(f"\n{len(failed)}/{len(checks)} item(s) failed verification", file=sys.stderr)
        return 1
    print(f"\nall {len(checks)} item(s) verified against root {args.root[:12]}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
