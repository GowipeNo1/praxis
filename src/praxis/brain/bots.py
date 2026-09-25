"""Bots — named teammates with a job, a memory, routines, and hand-offs (ADR-0031).

A bot is a JSON file in `<brain>/../bots/<slug>.json`. Its brief wraps the ADR-0030 task
brief: who it is, what it noted before. After a run the harness reads two sections out
of the report — `## Noted for next time` (durable facts → the bot's memory) and
`## Hand-offs` (`- @<bot>: <task>` → a run for that bot). Nothing is inferred: a bot
remembers only what it said it learned.
"""
from __future__ import annotations

import datetime
import json
import re
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

COLORS = ("teal", "orange", "blue", "violet", "rose", "lime", "amber", "sky")
MEMORY_CAP = 50
HANDOFF_MAX_HOPS = 2

SEED_BOTS = [
    {"name": "Chief of Staff", "color": "orange",
     "job": "Triages what comes in, answers from the company brain with evidence, and routes real work to the right bot.",
     "profiles": ["web"]},
    {"name": "Engineer", "color": "teal",
     "job": "Code changes on a fresh branch with the tests green, finished as a PR for you to merge.",
     "profiles": ["ecc"]},
    {"name": "Researcher", "color": "violet",
     "job": "Reads the web and the brain, comes back with cited notes and a recommendation.",
     "profiles": ["web", "scrape", "mcp"]},
]

BOT_RULES = """\
## Before you finish
- End the report with `## Noted for next time`: bullets of durable facts about how this team
  works that you learned on this task (none is fine — write `- nothing new`).
- If a piece of this belongs to another bot, add `## Hand-offs` with lines like
  `- @Researcher: compare X and Y`. Only these bots exist: {names}.
"""


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "bot"


@dataclass
class Bot:
    name: str
    job: str
    profiles: List[str] = field(default_factory=list)
    memory: List[str] = field(default_factory=list)
    color: str = "teal"
    created: str = ""

    @property
    def slug(self) -> str:
        return slug(self.name)


class BotStore:
    def __init__(self, directory: Path):
        self.dir = Path(directory)

    def _ensure_seeded(self) -> None:
        """The roster is never empty: whichever path touches it first seeds it."""
        self.dir.mkdir(parents=True, exist_ok=True)
        if not any(self.dir.glob("*.json")):
            for seed in SEED_BOTS:
                self.save(Bot(**seed, created=_now()))

    def list(self) -> List[Bot]:
        self._ensure_seeded()
        bots = [self._read(p) for p in sorted(self.dir.glob("*.json"))]
        return sorted([b for b in bots if b], key=lambda b: b.created)

    def get(self, name_or_slug: str) -> Optional[Bot]:
        self._ensure_seeded()
        path = self.dir / f"{slug(name_or_slug)}.json"
        return self._read(path) if path.exists() else None

    def save(self, bot: Bot) -> Bot:
        self.dir.mkdir(parents=True, exist_ok=True)
        bot.created = bot.created or _now()
        (self.dir / f"{bot.slug}.json").write_text(json.dumps(asdict(bot), indent=2), encoding="utf-8")
        return bot

    def delete(self, name_or_slug: str) -> bool:
        path = self.dir / f"{slug(name_or_slug)}.json"
        if path.exists():
            path.unlink()
            return True
        return False

    def _read(self, path: Path) -> Optional[Bot]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return Bot(**{k: data.get(k, v) for k, v in asdict(Bot("", "")).items()})
        except (OSError, ValueError, TypeError):
            return None


def brief_prefix(bot: Bot) -> str:
    lines = [f"# You are {bot.name}", "", bot.job, ""]
    if bot.memory:
        lines += ["## What you noted before", *[f"- {m}" for m in bot.memory[-30:]], ""]
    return "\n".join(lines)


def rules_for(bots: List[Bot]) -> str:
    return BOT_RULES.format(names=", ".join(f"@{b.name}" for b in bots) or "none")


_SECTION = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)


def _section(report: str, title: str) -> List[str]:
    """Bullets under the first `## <title>` heading (case-insensitive), up to the next heading."""
    parts = _SECTION.split(report)  # [pre, title1, body1, title2, body2, ...]
    for i in range(1, len(parts) - 1, 2):
        if parts[i].strip().lower().rstrip(":") == title.lower():
            return [re.sub(r"^[-*]\s+", "", ln).strip() for ln in parts[i + 1].splitlines()
                    if re.match(r"^\s*[-*]\s+\S", ln)]
    return []


def parse_report(report: str) -> Tuple[List[str], List[Tuple[str, str]]]:
    """→ (notes, hand-offs). A hand-off line is `@<bot>: <task>`; anything else is ignored."""
    notes = [n for n in _section(report, "Noted for next time")
             if n and n.lower() not in ("nothing new", "nothing new.", "none", "none.")]
    handoffs = []
    for line in _section(report, "Hand-offs"):
        m = re.match(r"^@([^:]+?)\s*:\s*(.+)$", line)
        if m:
            handoffs.append((m.group(1).strip(), m.group(2).strip()))
    return notes, handoffs


def learn(bot: Bot, notes: List[str], cap: int = MEMORY_CAP) -> List[str]:
    """Append new notes to the bot's memory (deduped, capped). Returns what was actually new."""
    known = {m.strip().lower() for m in bot.memory}
    new = [n for n in notes if n.strip() and n.strip().lower() not in known]
    bot.memory = (bot.memory + new)[-cap:]
    return new


# ── routines ──────────────────────────────────────────────────────────────────
EVERY = {"hourly": 3600, "daily": 86400, "weekly": 7 * 86400}


@dataclass
class Routine:
    id: str
    bot: str
    task: str
    every: str
    next_at: str
    created: str = ""
    last_run: str = ""


class RoutineStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def list(self) -> List[Routine]:
        if not self.path.exists():
            return []
        try:
            return [Routine(**r) for r in json.loads(self.path.read_text(encoding="utf-8"))]
        except (OSError, ValueError, TypeError):
            return []

    def _write(self, routines: List[Routine]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps([asdict(r) for r in routines], indent=2), encoding="utf-8")

    def add(self, bot: str, task: str, every: str, *, first_at: Optional[datetime.datetime] = None) -> Routine:
        if every not in EVERY:
            raise ValueError(f"every must be one of {', '.join(EVERY)}")
        first = first_at or (_utcnow() + datetime.timedelta(seconds=EVERY[every]))
        routine = Routine(id=uuid.uuid4().hex[:8], bot=bot, task=task, every=every,
                          next_at=first.isoformat(), created=_now())
        self._write(self.list() + [routine])
        return routine

    def remove(self, routine_id: str) -> bool:
        routines = self.list()
        kept = [r for r in routines if r.id != routine_id]
        self._write(kept)
        return len(kept) != len(routines)

    def due(self, now: Optional[datetime.datetime] = None) -> List[Routine]:
        now = now or _utcnow()
        return [r for r in self.list() if datetime.datetime.fromisoformat(r.next_at) <= now]

    def bump(self, routine_id: str, run_id: str, now: Optional[datetime.datetime] = None) -> None:
        now = now or _utcnow()
        routines = self.list()
        for r in routines:
            if r.id == routine_id:
                r.next_at = (now + datetime.timedelta(seconds=EVERY[r.every])).isoformat()
                r.last_run = run_id
        self._write(routines)


def _utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _now() -> str:
    return _utcnow().isoformat()
