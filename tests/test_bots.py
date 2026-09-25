"""Bots (ADR-0031): the roster, what a bot remembers, hand-offs, and routines."""
import datetime

import pytest

from praxis.brain import bots


def test_an_empty_roster_is_seeded_and_persisted(tmp_path):
    store = bots.BotStore(tmp_path / "bots")
    names = [b.name for b in store.list()]
    assert names == ["Chief of Staff", "Engineer", "Researcher"]
    assert (tmp_path / "bots" / "engineer.json").exists()
    assert store.get("Engineer").profiles == ["ecc"]


def test_create_update_delete(tmp_path):
    store = bots.BotStore(tmp_path / "bots")
    store.list()
    bot = store.save(bots.Bot(name="Sales Outbound", job="Overnight pipeline.", profiles=["web", "scrape"], color="orange"))
    assert store.get("sales-outbound").job == "Overnight pipeline."
    bot.job = "Pipeline, nightly."
    store.save(bot)
    assert store.get("Sales Outbound").job == "Pipeline, nightly."
    assert store.delete("Sales Outbound") and store.get("Sales Outbound") is None


def test_brief_prefix_carries_identity_and_memory():
    bot = bots.Bot(name="Engineer", job="Ships code.", memory=["Dana approves migrations.", "CI must be green."])
    prefix = bots.brief_prefix(bot)
    assert prefix.startswith("# You are Engineer\n\nShips code.")
    assert "## What you noted before" in prefix and "- Dana approves migrations." in prefix


def test_notes_and_handoffs_are_read_from_the_report():
    report = """Did the thing.

## Noted for next time
- Dana is the one who approves.
- They only sign annual.

## Hand-offs
- @Researcher: compare Hex and Sumble pricing
- not a handoff line
- @Chief of Staff: schedule the review
"""
    notes, handoffs = bots.parse_report(report)
    assert notes == ["Dana is the one who approves.", "They only sign annual."]
    assert handoffs == [("Researcher", "compare Hex and Sumble pricing"), ("Chief of Staff", "schedule the review")]


def test_nothing_new_is_not_a_memory_and_memory_is_deduped_and_capped():
    assert bots.parse_report("## Noted for next time\n- nothing new\n")[0] == []
    bot = bots.Bot(name="E", job="j", memory=["CI must be green."])
    assert bots.learn(bot, ["ci must be green.", "Dana approves."]) == ["Dana approves."]
    assert bot.memory == ["CI must be green.", "Dana approves."]
    bots.learn(bot, [f"fact {i}" for i in range(60)], cap=50)
    assert len(bot.memory) == 50 and bot.memory[-1] == "fact 59"


def test_rules_name_only_bots_that_exist():
    rules = bots.rules_for([bots.Bot(name="Engineer", job="j"), bots.Bot(name="Researcher", job="j")])
    assert "@Engineer, @Researcher" in rules and "## Noted for next time" in rules


def test_routines_are_due_on_schedule_and_bump_forward(tmp_path):
    store = bots.RoutineStore(tmp_path / "routines.json")
    t0 = datetime.datetime(2026, 9, 26, 9, 0, tzinfo=datetime.timezone.utc)
    r = store.add("Sales Outbound", "overnight outbound", "weekly", first_at=t0)
    assert store.due(t0 - datetime.timedelta(minutes=1)) == []
    assert [d.id for d in store.due(t0)] == [r.id]
    store.bump(r.id, "run-1", now=t0)
    again = store.list()[0]
    assert again.last_run == "run-1"
    assert datetime.datetime.fromisoformat(again.next_at) == t0 + datetime.timedelta(days=7)
    assert store.remove(r.id) and store.list() == []
    with pytest.raises(ValueError):
        store.add("x", "y", "fortnightly")


def test_catalog_covers_every_category_with_honest_jobs_and_valid_profiles():
    from praxis.brain import teammate as tm
    assert {b["category"] for b in bots.CATALOG} == set(bots.CATEGORIES)
    slugs = [b["slug"] for b in bots.CATALOG]
    assert len(slugs) == len(set(slugs)) and len(slugs) >= 18
    for b in bots.CATALOG:
        assert set(b["profiles"]) <= set(tm.PROFILES) and b["color"] in bots.COLORS and b["job"].endswith(".")
        if b["routine"]:
            assert b["routine"]["every"] in bots.EVERY
    # the eight jobs on x.ai/bot are all here, by name
    for name in ("Sales Outbound", "Talent Scout", "Paid Media", "Expense Manager", "Product Performance",
                 "Bug Reproduction", "Account Health", "Chief of Staff"):
        assert bots.template(name), name


def test_playbook_is_numbered_and_skips_blank_steps():
    task = bots.playbook_task("Weekly reporting", ["open the sheet", "", "  ", "export the totals"])
    assert task.splitlines()[1:] == ["1. open the sheet", "2. export the totals"]
    assert 'playbook "Weekly reporting"' in task
