"""S-X3 — certification transparency log (ADR-0023).

Gate, restated: the log verifies as a chain; removing or reordering any
historical entry breaks verification; revocation of a certified skill appears in
the log AND in the next rebuild.

Capability tests pin the chain and the two governance events. Regression tests
pin what must not move: a rebuild stays byte-identical, and `verify --recompute`
still reproduces now that the log is a sealed artifact file.
"""
import json

import pytest

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.transparency import (
    append_event,
    log_path,
    read_log,
    verify_log,
)
from praxis.commands.skills import approve_skill, revoke_skill, write_drafts
from praxis.contracts.brain_manifest_contract import RepositorySource
from praxis.distiller.skill_distiller import SkillDraft, SkillStep

CERTIFIED = "# Deploy\n\n1. praxis push  \n   Source: https://example.com/a#L1-L2\n"


def _draft(name="deploy"):
    return SkillDraft(
        name=name,
        topic="Deploy",
        description="Deploy the gateway",
        steps=[SkillStep(predicate="requires", object="praxis push",
                         evidence_url="https://example.com/a#L1-L2")],
    )


def _certify(store, name="deploy", certifier="alice"):
    write_drafts([_draft(name)], store)
    return approve_skill(name, store, certifier=certifier)


class TestChain:
    def test_first_entry_chains_from_empty(self, tmp_path):
        append_event(tmp_path, event="certify", skill="a.md", content=b"x", certifier="alice")
        (entry,) = read_log(tmp_path)
        assert entry["seq"] == 0
        assert entry["prev"] == ""
        assert entry["event"] == "certify"
        assert entry["certifier"] == "alice"
        assert verify_log(read_log(tmp_path)) == []

    def test_each_entry_links_to_its_predecessor(self, tmp_path):
        for i in range(3):
            append_event(tmp_path, event="certify", skill=f"{i}.md", content=b"x", certifier=None)
        entries = read_log(tmp_path)
        assert [e["seq"] for e in entries] == [0, 1, 2]
        assert [e["prev"] for e in entries[1:]] == [entries[0]["hash"], entries[1]["hash"]]
        assert verify_log(entries) == []

    def test_certifier_is_never_invented(self, tmp_path):
        append_event(tmp_path, event="certify", skill="a.md", content=b"x", certifier=None)
        assert read_log(tmp_path)[0]["certifier"] is None


class TestTamperDetection:
    @pytest.fixture
    def entries(self, tmp_path):
        for name in ("a.md", "b.md", "c.md"):
            append_event(tmp_path, event="certify", skill=name, content=name.encode(), certifier="alice")
        return read_log(tmp_path)

    def test_removing_a_historical_entry_breaks_verification(self, entries):
        assert verify_log([entries[0], entries[2]])

    def test_reordering_entries_breaks_verification(self, entries):
        assert verify_log([entries[0], entries[2], entries[1]])

    def test_editing_an_entry_breaks_verification(self, entries):
        entries[1]["skill"] = "privileged.md"
        assert verify_log(entries)

    def test_rewriting_an_entrys_own_hash_still_breaks_the_chain(self, entries):
        """The cheap forgery: edit the payload AND its hash. The next entry's
        `prev` no longer matches, so the chain still fails."""
        from praxis.brain.transparency import entry_hash

        entries[1]["skill"] = "privileged.md"
        entries[1]["hash"] = entry_hash(entries[1])
        assert verify_log(entries)

    def test_truncating_the_tail_is_not_reported(self, entries):
        """Honest limit, pinned so nobody claims otherwise: a chain with its tail
        cut off is internally consistent. Only a pinned head catches that."""
        assert verify_log(entries[:2]) == []


class TestGovernanceEvents:
    def test_approve_appends_a_certify_event(self, tmp_path):
        target = _certify(tmp_path)
        (entry,) = read_log(tmp_path)
        assert entry["event"] == "certify"
        assert entry["skill"] == "deploy.md"
        assert entry["certifier"] == "alice"
        assert target.exists()

    def test_revoke_removes_the_file_and_appends_a_revoke_event(self, tmp_path):
        target = _certify(tmp_path)
        revoke_skill("deploy", tmp_path, certifier="bob")
        assert not target.exists()
        # Same unchanged file → the two events agree on its hash (they disagreed
        # while certify hashed the pre-write string on a newline-translating OS).
        certify, revoke = read_log(tmp_path)
        assert certify["contentHash"] == revoke["contentHash"]
        events = [(e["event"], e["skill"], e["certifier"]) for e in read_log(tmp_path)]
        assert events == [("certify", "deploy.md", "alice"), ("revoke", "deploy.md", "bob")]
        assert verify_log(read_log(tmp_path)) == []

    def test_revoking_what_was_never_certified_is_an_error_not_an_event(self, tmp_path):
        with pytest.raises(ValueError):
            revoke_skill("nope", tmp_path, certifier="bob")
        assert read_log(tmp_path) == []

    def test_log_path_is_inside_the_store(self, tmp_path):
        assert log_path(tmp_path).parent == tmp_path


class TestBuildFailsClosedOnABrokenChain:
    def test_a_tampered_log_is_never_sealed(self, tmp_path, monkeypatch):
        import typer

        from praxis.commands.skills import certified_log

        monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(tmp_path))
        _certify(tmp_path)
        assert certified_log()  # honest log seals fine
        path = log_path(tmp_path)
        entry = json.loads(path.read_text().splitlines()[0])
        entry["skill"] = "privileged.md"
        path.write_text(json.dumps(entry, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        with pytest.raises(typer.Exit):  # message, not a traceback; never sealed
            certified_log()


class TestSealedIntoTheArtifact:
    def _write(self, brain_dir, *, skills, transparency):
        return write_artifact(
            brain_dir,
            workspace_id="ws1",
            workspace_name="ws",
            repositories=[RepositorySource(id="backend", source_commit="abc")],
            entities=[], claims=[], relationships=[],
            skills=skills,
            transparency=transparency,
        )

    def test_revocation_appears_in_the_next_rebuild(self, tmp_path):
        store, brain_dir = tmp_path / "store", tmp_path / "brain"
        _certify(store)
        self._write(brain_dir, skills={"deploy.md": CERTIFIED},
                    transparency=log_path(store).read_bytes())
        assert (brain_dir / "skills" / "deploy.md").exists()

        revoke_skill("deploy", store, certifier="bob")
        self._write(brain_dir, skills={}, transparency=log_path(store).read_bytes())

        # gone from what is served...
        assert not (brain_dir / "skills" / "deploy.md").exists()
        # ...and present as a recorded act inside the seal.
        sealed = (brain_dir / "governance" / "transparency.log").read_text(encoding="utf-8")
        assert [json.loads(l)["event"] for l in sealed.splitlines()] == ["certify", "revoke"]
        load_artifact(brain_dir, verify=True)  # seal covers the log

    def test_tampering_with_the_sealed_log_fails_the_seal(self, tmp_path):
        from praxis.errors import BrainError

        store, brain_dir = tmp_path / "store", tmp_path / "brain"
        _certify(store)
        self._write(brain_dir, skills={"deploy.md": CERTIFIED},
                    transparency=log_path(store).read_bytes())
        sealed = brain_dir / "governance" / "transparency.log"
        sealed.write_bytes(sealed.read_bytes().replace(b"deploy.md", b"deploi.md"))
        with pytest.raises(BrainError):
            load_artifact(brain_dir, verify=True)

    def test_no_log_means_no_governance_file(self, tmp_path):
        brain_dir = tmp_path / "brain"
        self._write(brain_dir, skills={}, transparency=None)
        assert not (brain_dir / "governance").exists()

    def test_rebuild_with_the_same_log_is_byte_identical(self, tmp_path):
        store, brain_dir = tmp_path / "store", tmp_path / "brain"
        _certify(store)
        log = log_path(store).read_bytes()
        first = self._write(brain_dir, skills={"deploy.md": CERTIFIED}, transparency=log)
        second = self._write(brain_dir, skills={"deploy.md": CERTIFIED}, transparency=log)
        assert first.brain_hash == second.brain_hash
        assert first.merkle_root == second.merkle_root
