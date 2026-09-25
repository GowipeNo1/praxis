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

CATEGORIES = ("Sales", "Marketing", "Product & Engineering", "Operations & Finance", "People", "Research", "Support")

# "Give each bot a job." Every template is honest about what a local, headless run can
# do: read what the founder keeps in the repo, read the web, draft into the branch,
# and leave a review list. None of them send, file, pay or publish — approval does.
CATALOG = [
    # Sales
    {"slug": "sales-outbound", "name": "Sales Outbound", "category": "Sales", "color": "orange",
     "profiles": ["web", "scrape"],
     "job": "Generates pipeline overnight: researches accounts on the web, scores contacts, drafts email and LinkedIn sequences in your voice, and leaves a review list. Nothing is sent.",
     "routine": {"every": "weekly", "task": "Overnight outbound: take the next 10 prospects from data/prospects.csv (create the file with a header row if it is missing), research each on the web, draft an email and a LinkedIn opener per prospect into outreach/drafts/<slug>.md in my voice, and end with a review list ranked by fit."}},
    {"slug": "account-health", "name": "Account Health", "category": "Sales", "color": "rose",
     "profiles": ["web", "mcp"],
     "job": "Watches the accounts you keep notes on for churn and expansion signals, and writes a weekly health note naming the three accounts to call this week.",
     "routine": {"every": "weekly", "task": "Account health: read every file under accounts/ (create the folder with a README if missing), rate each account red/amber/green with the evidence, and write reports/account-health-<date>.md naming three accounts to call and why."}},
    {"slug": "deal-desk", "name": "Deal Desk", "category": "Sales", "color": "amber",
     "profiles": ["web"],
     "job": "Turns a call transcript or thread into a proposal draft, a pricing sanity check against your own past deals, and the follow-up email, all as drafts.",
     "routine": None},
    # Marketing
    {"slug": "paid-media", "name": "Paid Media", "category": "Marketing", "color": "sky",
     "profiles": ["web", "scrape"],
     "job": "Reviews the campaign exports you drop in, drafts ad copy variants and audience notes, and writes the weekly performance note with the one change to make.",
     "routine": {"every": "weekly", "task": "Paid media week: read the newest export under marketing/ads/ (say so if there is none), summarise spend and results per campaign, draft three copy variants for the weakest ad, and write marketing/reports/ads-<date>.md with one change to make."}},
    {"slug": "content-writer", "name": "Content Writer", "category": "Marketing", "color": "violet",
     "profiles": ["web", "scrape"],
     "job": "Drafts posts, launch notes and docs in your voice from the brain's evidence, cited, into content/drafts/ for you to publish.",
     "routine": None},
    {"slug": "growth-seo", "name": "Growth & SEO", "category": "Marketing", "color": "lime",
     "profiles": ["web", "scrape"],
     "job": "Audits your pages, finds the queries you should rank for, and drafts the briefs and page fixes as a branch for you to merge.",
     "routine": {"every": "weekly", "task": "SEO sweep: scrape the site listed in marketing/site.txt (create it with a placeholder if missing and stop), list the ten pages that matter, note titles, descriptions and headings that are missing or weak, and draft fixes into marketing/seo/<date>.md."}},
    {"slug": "community", "name": "Community & Social", "category": "Marketing", "color": "teal",
     "profiles": ["web", "scrape"],
     "job": "Reads the public threads where your users talk, drafts replies for you to post, and writes a weekly digest of what they asked for.",
     "routine": {"every": "weekly", "task": "Community digest: read the sources listed in community/sources.txt (create it with instructions if missing and stop), collect what users asked for this week, draft replies into community/drafts/, and write community/digest-<date>.md."}},
    # Product & Engineering
    {"slug": "engineer", "name": "Engineer", "category": "Product & Engineering", "color": "teal",
     "profiles": ["ecc"],
     "job": "Code changes on a fresh branch with the tests green, finished as a PR for you to merge.",
     "routine": None},
    {"slug": "bug-reproduction", "name": "Bug Reproduction", "category": "Product & Engineering", "color": "rose",
     "profiles": ["ecc"],
     "job": "Takes a bug report, reproduces it with a failing test on a fresh branch, and either fixes it or hands you the smallest reproduction.",
     "routine": None},
    {"slug": "product-performance", "name": "Product Performance", "category": "Product & Engineering", "color": "blue",
     "profiles": ["ecc", "web"],
     "job": "Reads the telemetry and logs you keep in the repo, writes the daily product performance digest, and flags regressions with the commit that likely caused them.",
     "routine": {"every": "daily", "task": "Product performance digest: read what changed in the last day (git log, tests, any metrics files under data/ or telemetry/), write reports/product-<date>.md with what improved, what regressed and the commit most likely responsible."}},
    {"slug": "qa-release", "name": "QA & Release", "category": "Product & Engineering", "color": "amber",
     "profiles": ["ecc"],
     "job": "Runs the suite, walks the release checklist, drafts the changelog from merged commits, and stops at anything red.",
     "routine": {"every": "weekly", "task": "Release check: run the test suite, draft CHANGELOG entries from the week's commits, walk docs/RELEASE_CHECKLIST.md if it exists, and report anything red without fixing it."}},
    {"slug": "devops", "name": "DevOps & Infra", "category": "Product & Engineering", "color": "sky",
     "profiles": ["ecc", "mcp"],
     "job": "Keeps CI, Docker and deploy configs healthy: pins, upgrades and cost notes as small branches for you to merge.",
     "routine": {"every": "weekly", "task": "Infra week: review CI workflows, Dockerfile and deploy configs for stale pins, failing steps and obvious cost; make one small safe improvement on this branch and list the rest."}},
    # Operations & Finance
    {"slug": "chief-of-staff", "name": "Chief of Staff", "category": "Operations & Finance", "color": "orange",
     "profiles": ["web"],
     "job": "Triages what comes in, answers from the company brain with evidence, and routes real work to the right bot.",
     "routine": {"every": "daily", "task": "Morning triage: read SHARED_TASK_NOTES.md and the last day of git log, list the three things that most need the founder today with evidence, and hand anything concrete to the right bot."}},
    {"slug": "expense-manager", "name": "Expense Manager", "category": "Operations & Finance", "color": "lime",
     "profiles": ["web"],
     "job": "Categorises the receipts and card exports you drop in finance/, reconciles them against the budget, and drafts the monthly summary.",
     "routine": {"every": "weekly", "task": "Expenses: read new files under finance/inbox/ (create it if missing and stop), categorise each line, append to finance/ledger.csv, flag anything over budget in finance/budget.md, and write finance/summary-<date>.md."}},
    {"slug": "bookkeeper", "name": "Bookkeeper", "category": "Operations & Finance", "color": "amber",
     "profiles": ["web"],
     "job": "Keeps the ledger files tidy, flags anything unreconciled, and prepares exactly what the accountant asks for.",
     "routine": {"every": "weekly", "task": "Books: check finance/ledger.csv for duplicates, gaps and unreconciled rows, fix the mechanical ones on this branch, and write finance/books-<date>.md listing what needs a human."}},
    {"slug": "legal-compliance", "name": "Legal & Compliance", "category": "Operations & Finance", "color": "violet",
     "profiles": ["web", "scrape"],
     "job": "Reviews contracts and policies against the rules the brain holds, drafts redlines and the compliance checklist. It never files or signs anything.",
     "routine": None},
    # People
    {"slug": "talent-scout", "name": "Talent Scout", "category": "People", "color": "blue",
     "profiles": ["web", "scrape"],
     "job": "Sources candidates for an open role from public profiles, scores them against the job, and drafts the first message for you to send.",
     "routine": {"every": "weekly", "task": "Talent scout: for each open role in hiring/roles/ (create the folder with a template if missing and stop), find ten public candidates on the web, score them against the role, and write hiring/candidates-<date>.md with a draft first message each."}},
    {"slug": "recruiting-coordinator", "name": "Recruiting Coordinator", "category": "People", "color": "rose",
     "profiles": ["web"],
     "job": "Keeps the pipeline file current, drafts interview plans and feedback summaries, and schedules nothing without you.",
     "routine": None},
    # Research
    {"slug": "researcher", "name": "Researcher", "category": "Research", "color": "violet",
     "profiles": ["web", "scrape", "mcp"],
     "job": "Reads the web and the brain, comes back with cited notes and a recommendation.",
     "routine": None},
    {"slug": "competitive-intel", "name": "Competitive Intel", "category": "Research", "color": "sky",
     "profiles": ["web", "scrape"],
     "job": "Tracks competitors' sites, changelogs and pricing pages, and writes the weekly diff of what changed and what it means for you.",
     "routine": {"every": "weekly", "task": "Competitive diff: scrape every URL in research/competitors.txt (create it with instructions if missing and stop), compare with last week's snapshots under research/snapshots/, save new snapshots, and write research/competitive-<date>.md with what changed."}},
    # Support
    {"slug": "support-triage", "name": "Support Triage", "category": "Support", "color": "teal",
     "profiles": ["web", "mcp"],
     "job": "Reads the support queue export, groups the issues, drafts replies from the brain's evidence, and escalates what needs a human.",
     "routine": {"every": "daily", "task": "Support triage: read the newest export under support/inbox/ (create it if missing and stop), group tickets by cause, draft a cited reply per group into support/drafts/, and list the ones that need a human."}},
    {"slug": "customer-success", "name": "Customer Success", "category": "Support", "color": "orange",
     "profiles": ["web"],
     "job": "Prepares review notes and onboarding checklists per account from what the brain knows, and drafts the check-in emails for you to send.",
     "routine": None},
]


def template(slug_or_name: str) -> Optional[Dict]:
    key = slug(slug_or_name)
    return next((t for t in CATALOG if t["slug"] == key), None)


def playbook_task(name: str, steps: List[str]) -> str:
    """"Show a bot how it's done", in text: the steps become the task a routine repeats."""
    cleaned = [s.strip() for s in steps if s and s.strip()]
    lines = [f"Follow the playbook \"{name}\" exactly, in order, and report the outcome of every step:"]
    lines += [f"{i}. {step}" for i, step in enumerate(cleaned, 1)]
    return "\n".join(lines)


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
