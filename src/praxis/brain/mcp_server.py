"""BrainMCPServer — serves a loaded brain artifact over the MCP tool-call protocol.

Zero-key by design: every tool is keyword/graph-based, not LLM-based, so
`praxis mcp` works with no API key configured (LLM-enriched querying is a
future upgrade layered on top, never a prerequisite).

`handle_request`/`list_tools`/`call_tool` are pure functions of a `LoadedBrain`
— testable directly without spawning a subprocess. `commands/mcp.py` is the
thin stdio-framing wrapper (newline-delimited JSON-RPC, matching the existing
`the original eldrion-os MCP` wire protocol so Claude Code's client
needs no changes).

Sprint 55 additions: governance.* and session.* tools ported from the platform
brain onto the CLI artifact brain — making (A) canonical for Phase 1.5.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sqlite3
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from praxis.brain.artifact import LoadedBrain
from praxis.contracts.brain_manifest_contract import BRAIN_FORMAT_VERSION
import praxis.brain.governance as _gov
import praxis.brain.sessions as _ses

PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "praxis-brain"

# Pure function words only — never deontic/obligation terms (must, required,
# approval, ...), which carry the signal this brain's claims are ranked on.
_FTS_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for",
    "from", "how", "in", "is", "it", "its", "of", "on", "or", "that", "the",
    "this", "to", "was", "were", "what", "when", "where", "which", "who",
    "why", "will", "with",
    # Auxiliaries and pronouns — the same grammatical class as the row above,
    # missed when it was first written. They are not merely noise: `ask` scores a
    # question by how much of it the corpus grounds, so a stray "our" or "have"
    # both dilutes that ratio and, being absent from most corpora, counts as an
    # unanswerable aspect of the question. "what must migrations have" was
    # refused on "have" alone. Deontic words (must, should, required, approval)
    # are deliberately NOT here — they carry the signal claims are ranked on, and
    # `test_a_rare_deontic_word_still_searches` pins that.
    "am", "been", "being", "had", "has", "have", "he", "her", "his", "i",
    "me", "my", "our", "she", "them", "their", "they", "us", "we", "you",
    "your",
})

_TOOLS = [
    # ── Original 4 tools ────────────────────────────────────────────────────
    {
        "name": "search",
        "description": "Keyword search over the compiled brain's claims (facts with evidence).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["query"],
        },
    },
    {
        "name": "ask",
        "description": "Ask a question; answered from claims already in the compiled brain, with evidence.",
        "inputSchema": {
            "type": "object",
            "properties": {"question": {"type": "string"}},
            "required": ["question"],
        },
    },
    {
        "name": "graph",
        "description": "Look up an entity and its relationships in the compiled brain's knowledge graph.",
        "inputSchema": {
            "type": "object",
            "properties": {"entity": {"type": "string"}},
            "required": ["entity"],
        },
    },
    {
        "name": "skills",
        "description": "List or read rendered skill files (evidence-cited organizational summaries).",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Skill filename; omit to list all."}},
        },
    },
    {
        "name": "get_context",
        "description": "Task-relevant onboarding context: the rules, decisions, and citations for a task, from the compiled brain (S6 wedge).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "The task or area to gather context for."},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["task"],
        },
    },
    # ── Governance tools (Sprint 55) ─────────────────────────────────────────
    {
        "name": "governance.status",
        "description": "Returns a composite governance health score, letter grade, and active violations count.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "governance.adrs",
        "description": "Lists all ADRs found in the compiled brain artifact with their status.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "governance.drift",
        "description": "Runs a compliance drift check to identify claims that reference non-accepted ADRs.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "governance.reviews",
        "description": "Lists claims with low confidence that warrant human review.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "governance.skill_drift",
        "description": "Flags certified skills gone stale — a claim contradicts a skill step's rule.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    # ── Session tools (Sprint 55) ────────────────────────────────────────────
    {
        "name": "session.create",
        "description": "Create a new conversation session for this workspace.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Human-readable session title."},
                "context_tags": {"type": "array", "items": {"type": "string"}},
            },
        },
    },
    {
        "name": "session.list",
        "description": "List all active sessions for this workspace.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "session.get",
        "description": "Get metadata for a specific session.",
        "inputSchema": {
            "type": "object",
            "properties": {"session_id": {"type": "string"}},
            "required": ["session_id"],
        },
    },
    {
        "name": "session.messages",
        "description": "Return the full message history for a session.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "limit": {"type": "integer", "default": 50},
            },
            "required": ["session_id"],
        },
    },
    {
        "name": "session.add_message",
        "description": "Append a message (prompt/response pair) to a session.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "role": {"type": "string", "enum": ["user", "assistant", "system"]},
                "content": {"type": "string"},
            },
            "required": ["session_id", "role", "content"],
        },
    },
    {
        "name": "session.context",
        "description": "Returns ranked context (claims, ADRs, skills) relevant to the current task.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "task": {"type": "string", "description": "The current task or question to contextualise."},
                "limit": {"type": "integer", "default": 5},
            },
        },
    },
    {
        "name": "session.steer",
        "description": "Inject a live steering prompt to redirect an active agent mid-flight (ADR-0029).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "instruction": {"type": "string", "description": "Steering instruction to redirect the agent."},
            },
            "required": ["session_id", "instruction"],
        },
    },
    {
        "name": "session.approve",
        "description": "Live human co-certification of a candidate rule or skill during a session (ADR-0009/ADR-0029).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "skill_name": {"type": "string", "description": "Name of the skill to certify."},
                "citation_url": {"type": "string", "description": "Source citation URL."},
            },
            "required": ["session_id", "skill_name"],
        },
    },
    {
        "name": "session.handoff",
        "description": "Transfer primary driver control of an active agent session to another team member (ADR-0029).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "new_driver": {"type": "string", "description": "Target participant actor ID."},
            },
            "required": ["session_id", "new_driver"],
        },
    },
]



class BrainMCPServer:
    def __init__(self, brain: LoadedBrain, *, on_skill_read=None):
        # on_skill_read lets the client surface count a read without the core
        # importing it: praxis-cli records an ADR-0008 telemetry event here.
        # Local-only by that ADR — the core never transmits anything.
        self._brain = brain
        self._on_skill_read = on_skill_read
        # ponytail: one lock guarding a read-only, __init__-built FTS conn. The conn
        # is shared across the gateway's request threads (check_same_thread=False);
        # CPython sqlite is serialized-mode, and nothing writes after __init__, so a
        # single lock is sound. Per-thread conns only if FTS reads ever contend.
        self._fts_lock = threading.Lock()
        self._fts_conn = self._build_fts_index()
        self._sealed_cache: Optional[Dict[str, bytes]] = None

    def _build_fts_index(self) -> Optional[sqlite3.Connection]:
        """Build an in-memory SQLite FTS5 index over claims (stemmed, bm25-ranked
        search — stdlib, no AI, no dep). Returns None if FTS5 isn't compiled into
        this Python's sqlite3 (rare on Windows/macOS/manylinux); `_search` then
        falls back to the plain substring scan, so search always works."""
        try:
            conn = sqlite3.connect(":memory:", check_same_thread=False)
            conn.execute("CREATE VIRTUAL TABLE claims_fts USING fts5(text, tokenize='porter')")
            conn.executemany(
                "INSERT INTO claims_fts(rowid, text) VALUES (?, ?)",
                [
                    (i, f"{c.subject} {c.predicate} {c.object} {c.metadata.get('human_readable', '')}")
                    for i, c in enumerate(self._brain.claims)
                ],
            )
            return conn
        except sqlite3.Error:
            return None

    @staticmethod
    def query_terms(query: str) -> List[str]:
        """Content terms of a question. Split on non-word characters (not
        `.split()`) so a hyphenated compound like 'sync-tool' becomes two
        independent terms, not a quoted phrase FTS5 would read as a strict
        adjacency match. Function words are dropped so they can't out-vote the
        few specific terms that actually distinguish one claim from another —
        keeping every deontic/obligation word (must, required, approval, ...),
        since that's exactly the signal claims are ranked on here. Falls back to
        the raw tokens if the question is nothing but function words."""
        tokens = re.findall(r"\w+", query.lower())
        return [t for t in tokens if t not in _FTS_STOPWORDS] or tokens

    @staticmethod
    def discriminating_terms(terms: List[str], texts: List[tuple]) -> List[str]:
        """Drop query terms carried by most of the corpus — they distinguish nothing.

        The fixed `_FTS_STOPWORDS` list cannot do this job: the words that flood a
        *governance* corpus are the deontic ones ("must", "required", "approval"),
        and those are precisely the terms that must stay searchable in a corpus
        where they are rare. So the corpus decides, not a vocabulary. Without it,
        every question containing "must" matches every rule in the brain, and an
        absent topic gets a confident wrong claim instead of an honest refusal —
        the recorded 2026-07-26 demo blocker.
        """
        n = len(texts)
        # Discrimination needs something to discriminate between. Below two
        # claims there is no pair to separate, so "carried by most of the corpus"
        # is not a signal — it would drop every term of a one-claim brain and
        # make search answer nothing at all.
        if n < 2:
            return terms
        # ponytail: majority cut-off, no tuning knob. Swap in an IDF weighting if
        # ranking order (not just membership) starts to mislead on a real corpus.
        return [t for t in terms if sum(1 for _, txt in texts if t in txt) * 2 <= n]

    def _corpus(self) -> List[tuple]:
        return [
            (c, f"{c.subject} {c.predicate} {c.object} {c.metadata.get('human_readable', '')}".lower())
            for c in self._brain.claims
        ]

    @staticmethod
    def _fts_match_expr(terms: List[str]) -> str:
        """Quoting each term keeps FTS5 operator syntax (stray '-'/':') from
        breaking the MATCH parse."""
        return " OR ".join('"' + t.replace('"', '""') + '"' for t in terms)

    # ── MCP tool surface ─────────────────────────────────────────────────────

    def list_tools(self) -> List[Dict]:
        return _TOOLS

    def call_tool(self, name: str, arguments: Dict, *, actor: Optional[str] = None) -> Any:
        # Session tools are partitioned by actor (ADR-0014 §4). The caller's
        # identity is supplied by the transport — the authenticated session
        # subject on the gateway — and always overrides anything in the request
        # body, so a client cannot name itself someone else.
        if actor is not None and name.startswith("session."):
            arguments = {**arguments, "actor": actor}
        # Original 4 tools
        if name == "search":
            return self._search(arguments.get("query", ""), int(arguments.get("limit", 10)))
        if name == "ask":
            return self._ask(arguments.get("question", ""))
        if name == "graph":
            return self._graph(arguments.get("entity", ""))
        if name == "skills":
            return self._skills(arguments.get("name"), actor=actor)
        if name == "get_context":
            from praxis.brain.onboarding import get_context
            ctx = get_context(self._brain, arguments.get("task", ""),
                              int(arguments.get("limit", 10)))
            for item in ctx["claims"]:  # S-X2: context claims prove themselves too
                item.update(self.claim_proof(item["id"]))
            return ctx

        # Governance tools
        if name == "governance.status":
            return _gov.governance_status(self._brain, arguments)
        if name == "governance.adrs":
            return _gov.governance_adrs(self._brain, arguments)
        if name == "governance.drift":
            return _gov.governance_drift(self._brain, arguments)
        if name == "governance.skill_drift":
            return _gov.skill_drift(self._brain, arguments)
        if name == "governance.reviews":
            return _gov.governance_reviews(self._brain, arguments)

        # Session tools — Multiplayer-by-Default (ADR-0029)
        if name == "session.create":
            return _ses.session_create(self._brain, arguments)
        if name == "session.list":
            return _ses.session_list(self._brain, arguments)
        if name == "session.get":
            return _ses.session_get(self._brain, arguments)
        if name == "session.messages":
            return _ses.session_messages(self._brain, arguments)
        if name == "session.add_message":
            return _ses.session_add_message(self._brain, arguments)
        if name == "session.context":
            return _ses.session_context(self._brain, arguments)
        if name == "session.steer":
            return _ses.session_steer(self._brain, arguments)
        if name == "session.approve":
            return _ses.session_approve(self._brain, arguments)
        if name == "session.handoff":
            return _ses.session_handoff(self._brain, arguments)


        raise KeyError(f"Unknown tool: {name}")

    def _search(self, query: str, limit: int) -> Dict:
        texts = self._corpus()
        # The corpus filter runs *before* retrieval, not as a re-rank: bm25 orders
        # what it is given but never withholds it, so a term every claim carries
        # still returns the whole corpus, ranked. Membership is the honesty
        # property here — an absent topic must return nothing at all.
        terms = self.discriminating_terms(self.query_terms(query), texts)
        if not terms:
            return {"results": []}

        match_expr = self._fts_match_expr(terms)
        if self._fts_conn is not None and match_expr:
            try:
                with self._fts_lock:  # shared conn across gateway threads — serialize reads
                    cur = self._fts_conn.execute(
                        "SELECT rowid FROM claims_fts WHERE claims_fts MATCH ? "
                        "ORDER BY bm25(claims_fts) LIMIT ?",
                        (match_expr, limit),
                    )
                    rowids = [r[0] for r in cur.fetchall()]
                if rowids:
                    return {"results": [self._claim_view(self._brain.claims[i]) for i in rowids]}
            except sqlite3.OperationalError:
                pass  # malformed MATCH expression → fall through to substring scan
        return self._search_substring(terms, texts, limit)

    def _search_substring(self, terms: List[str], texts: List[tuple], limit: int) -> Dict:
        scored = []
        for c, text in texts:
            score = sum(text.count(t) for t in terms)
            if score > 0:
                scored.append((score, c))
        scored.sort(key=lambda pair: -pair[0])
        return {"results": [self._claim_view(c) for _, c in scored[:limit]]}

    # Two gates, because they catch different failures and neither alone works.
    #
    # GROUNDING is the primary one. A question term the corpus does not contain
    # *anywhere* is direct evidence the brain holds nothing on that aspect of the
    # question. Measured on the real ruff brain (228 claims), this separates
    # cleanly where coverage does not — answerable questions land at 0.00-0.17
    # ungrounded, unanswerable ones at 0.40-0.75:
    #
    #   "our refund policy for enterprise customers"  0.40   (refund, enterprise)
    #   "our SOC2 audit schedule"                     0.75   (soc2, audit, schedule)
    #   "payroll for contractors"                     0.50   (payroll, contractors)
    #   "formatter handle a trailing comma"           0.00
    #   "when is a new version tagged and released"   0.00
    #   "a comma at the end of a parameters list"     0.17   (happen)
    #
    # 1/3 sits in the gap with margin on both sides. Re-measure before moving it.
    _ASK_MAX_UNGROUNDED = 1 / 3

    # COVERAGE is the secondary gate: the terms may all exist in the corpus while
    # the claims actually served address none of them. It cannot be the primary
    # gate — "refund policy" and "trailing comma" both score exactly 0.60, which
    # is what let the live failure through when this was the only check.
    _ASK_COVERAGE_FLOOR = 0.5

    def _ask(self, question: str) -> Dict:
        found = self._search(question, limit=5)["results"]
        if found and not self._answers_the_question(question, found):
            found = []
        if not found:
            return {
                "answer": "The compiled brain has no claims matching this question.",
                "evidence": [],
            }
        answer = " ".join(r["statement"] for r in found)
        return {"answer": answer, "evidence": found}

    def _answers_the_question(self, question: str, results: List[Dict]) -> bool:
        """Does the retrieved evidence address the question, or just touch a word?

        `search` returning a hit is not sufficient grounds to answer. Asked "what
        is our refund policy for enterprise customers" against a corpus about
        linting, the deployed gateway returned a paragraph of real, correctly-cited
        claims that addressed none of it — matched solely on "policy". Nothing was
        fabricated, and that is the point: stitching genuine claims into a reply to
        a question they do not answer misleads exactly as an invented one would.

        So the test is coverage, not membership: what fraction of the terms that
        carry the question's meaning actually occur in the evidence returned. The
        term set is the corpus-derived discriminating set `search` itself uses —
        never a hardcoded stopword list, per `test_a_rare_deontic_word_still_searches`.

        The check must match terms exactly the way retrieval does. A first cut
        compared raw substrings and refused "who approves and who reviews" against
        claims saying "approved"/"reviewed" — the FTS index is built with
        `tokenize='porter'`, so retrieval stems and a stricter test silently
        suppresses real answers. Coverage therefore reuses the same index.
        """
        terms = self.discriminating_terms(self.query_terms(question), self._corpus())
        if not terms:
            return False
        served = self._served_rows(results)
        if not served:
            return False

        rows = {t: self._rows_matching(t) for t in terms}
        ungrounded = [t for t in terms if not rows[t]]
        if len(ungrounded) / len(terms) >= self._ASK_MAX_UNGROUNDED:
            return False  # the corpus has nothing on what makes this question specific

        covered = sum(1 for t in terms if rows[t] & served)
        return covered / len(terms) >= self._ASK_COVERAGE_FLOOR

    def _served_rows(self, results: List[Dict]) -> set:
        """Claim ids in the result set, as corpus row indices."""
        by_id = {c.id: i for i, c in enumerate(self._brain.claims)}
        return {by_id[r["id"]] for r in results if r.get("id") in by_id}

    def _rows_matching(self, term: str) -> set:
        """Rows a single term retrieves, under retrieval's own matching rules."""
        if self._fts_conn is not None:
            try:
                with self._fts_lock:  # shared conn across gateway threads
                    cur = self._fts_conn.execute(
                        "SELECT rowid FROM claims_fts WHERE claims_fts MATCH ?",
                        (self._fts_match_expr([term]),),
                    )
                    return {r[0] for r in cur.fetchall()}
            except sqlite3.OperationalError:
                pass  # malformed MATCH → fall through to the substring rule
        return {i for i, (_, text) in enumerate(self._corpus()) if term in text}

    def _graph(self, entity: str) -> Dict:
        needle = entity.lower()
        matches = [e for e in self._brain.entities if needle in e.name.lower()]
        ids = {e.id for e in matches}
        rels = [
            {"source": r.source, "target": r.target, "type": r.type}
            for r in self._brain.relationships
            if r.source in ids or r.target in ids
        ]
        return {
            "entities": [{"id": e.id, "name": e.name, "kind": e.kind} for e in matches],
            "relationships": rels,
        }

    def _skills(self, name: Optional[str], *, actor: Optional[str] = None) -> Dict:
        skills_dir = self._brain.brain_dir / "skills"
        if not skills_dir.exists():
            return {"files": []}
        if name:
            target = skills_dir / name
            if not target.exists() or target.parent != skills_dir:
                raise FileNotFoundError(f"No such skill file: {name}")
            content = target.read_text(encoding="utf-8")
            self._record_skill_read(name, actor)  # executions/week meter (G6a)
            return {"name": name, "content": content, **self.proof_block(f"skills/{name}")}
        return {"files": sorted(p.name for p in skills_dir.glob("*.md"))}

    def _record_skill_read(self, name: str, actor: Optional[str] = None) -> None:
        """Append a timestamped, attributed read of a certified skill — the
        executions/week meter. An agent reading a certified skill IS an execution.
        Local file only, never transmitted (ADR-0008). Fail-open: metering must
        never break serving.

        `actor` (S-M1) is the executor end of the audit chain: the authenticated
        session subject when the transport knows one (gateway), else the local
        `PRAXIS_IDENTITY` — the same identity ADR-0009 stamps on an approval, so
        certifier and executor are comparable names. Never invented: an unknown
        actor stays null rather than becoming "local" or a machine fingerprint.
        This row stays in the local/workspace log; it must not reach the
        ADR-0008 telemetry counters, which record no identities at all."""
        try:
            meter = self._brain.brain_dir.parent / "skill_reads.jsonl"
            rec = {"skill": name, "at": datetime.datetime.now().isoformat(timespec="seconds"),
                   "actor": actor or os.environ.get("PRAXIS_IDENTITY") or None}
            with meter.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
            if self._on_skill_read is not None:
                self._on_skill_read(name)
        except Exception:
            pass

    # ── Verifiable answers (S-X2) ────────────────────────────────────────────

    def _units(self) -> Dict[str, bytes]:
        """The sealed leaves, read once — the artifact is immutable while served.

        ponytail: whole artifact in memory on the first proof request. It is
        already fully loaded by `load_artifact`; stream only if artifacts
        outgrow that.
        """
        if self._sealed_cache is None:
            from praxis.brain.artifact import _collect_hashable_files, sealed_units
            self._sealed_cache = sealed_units(_collect_hashable_files(self._brain.brain_dir))
        return self._sealed_cache

    def proof_block(self, path: str) -> Dict:
        """`{merkle_path, root, certifier}` for one sealed unit (S-X2).

        `root: None` when the unit is not sealed (pre-S-X1 artifact, or a path
        outside the tree) — an unprovable answer says so rather than shipping a
        proof shape that would verify against nothing.
        """
        root = self._brain.manifest.merkle_root
        units = self._units()
        certifier = (self._brain.manifest.attestation or {}).get("compiledBy")
        if not root or path not in units:
            return {"merkle_path": [], "root": None, "certifier": certifier}
        from praxis.brain.merkle import inclusion_proof
        return {"merkle_path": inclusion_proof(units, path), "root": root,
                "certifier": certifier}

    def claim_proof(self, claim_id: str) -> Dict:
        """`{sealed, merkle_path, root, certifier}` for one claim — everything a
        consumer needs to check a served claim against a pinned root."""
        from praxis.brain.artifact import CLAIM_LEAF_PREFIX
        leaf_path = f"{CLAIM_LEAF_PREFIX}{claim_id}"
        # The exact bytes the proof is over. The consumer re-derives the leaf
        # from these and cross-checks the displayed fields against them, so a
        # gateway cannot alter what it shows while proving what it sealed.
        return {"sealed": self._units().get(leaf_path, b"").decode("utf-8"),
                **self.proof_block(leaf_path)}

    def _claim_view(self, c) -> Dict:
        return {
            "id": c.id,
            "subject": c.subject,
            "predicate": c.predicate,
            "object": c.object,
            "confidence": c.confidence,
            "statement": c.metadata.get("human_readable", f"{c.subject} {c.predicate} {c.object}"),
            "source": c.metadata.get("source", "compiler"),
            # A claim served without its permalink is an uncited citation — the
            # agent over MCP gets the same evidence link the CLI prints (ADR-0010 §6).
            "evidence_url": c.metadata.get("evidence_url", ""),
            **self.claim_proof(c.id),
        }

    # ── JSON-RPC 2.0 framing ─────────────────────────────────────────────────

    def handle_request(self, request: Dict, *, actor: Optional[str] = None) -> Optional[Dict]:
        """Return a JSON-RPC response dict, or None for notifications (no reply).

        `actor` is the authenticated caller when the transport knows one; it
        partitions session state so workspace members cannot read each other's
        conversations. Omitted, behaviour is byte-identical to before."""
        method = request.get("method")
        req_id = request.get("id")

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": SERVER_NAME, "version": BRAIN_FORMAT_VERSION},
                },
                "id": req_id,
            }
        if method in ("notifications/initialized", "notifications/cancelled"):
            return None
        if method == "tools/list":
            return {"jsonrpc": "2.0", "result": {"tools": self.list_tools()}, "id": req_id}
        if method == "tools/call":
            params = request.get("params", {}) or {}
            try:
                result_data = self.call_tool(params.get("name"), params.get("arguments", {}) or {},
                                             actor=actor)
                return {
                    "jsonrpc": "2.0",
                    "result": {"content": [{"type": "text", "text": json.dumps(result_data, indent=2)}]},
                    "id": req_id,
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "error": {"code": -32603, "message": f"Tool call failed: {exc}"},
                    "id": req_id,
                }
        return {
            "jsonrpc": "2.0",
            "error": {"code": -32601, "message": f"Method not found: {method}"},
            "id": req_id,
        }
