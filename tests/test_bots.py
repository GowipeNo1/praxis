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
