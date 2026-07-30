"""S-X5 — quorum certification: m-of-n approval (ADR-0024).

Gate, restated: a 2-of-3 skill refuses to seal with one approval, seals with
two, and each approval is independently attributable; single-certifier path
unchanged. RED first.

Capability tests pin the m-of-n threshold and the attribution of each approval.
Regression tests pin what must not move: a skill with no `quorum:` frontmatter
certifies on one approval exactly as before, and the transparency chain still
verifies across the new event type.
"""
import pytest

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain import quorum
from praxis.brain.transparency import read_log, sealed_bytes, verify_log
from praxis.commands.skills import (
    approve_skill,
    collect_certified,
    list_skills,
    write_drafts,
)
from praxis.contracts.brain_manifest_contract import RepositorySource
from praxis.distiller.skill_distiller import SkillDraft, SkillStep


def _draft(name="deploy"):
    return SkillDraft(
        name=name,
        topic="Deploy",
        description="Deploy the gateway",
        steps=[SkillStep(predicate="requires", object="praxis push",
                         evidence_url="https://example.com/a#L1-L2")],
    )


def _write_draft(store, name="deploy", *, quorum_n=None, certifiers=None):
    """Write a draft, optionally declaring an m-of-n certification policy."""
    write_drafts([_draft(name)], store)
    path = store / "drafts" / f"{name}.md"
    if quorum_n is None:
        return path
    md = path.read_text(encoding="utf-8")
    policy = f"quorum: {quorum_n}\n"
    if certifiers is not None:
        policy += "certifiers: " + ", ".join(certifiers) + "\n"
    lines = md.splitlines(keepends=True)
    close = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    path.write_text("".join(lines[:close]) + policy + "".join(lines[close:]),
                    encoding="utf-8")
    return path


def _certified(store):
    return list_skills(store)["certified"]


def _drafts(store):
    return list_skills(store)["drafts"]


class TestThreshold:
    """Clause 1 + 2: refuses to seal at one approval, seals at two."""

    def test_one_approval_does_not_seal(self, tmp_path):
        _write_draft(tmp_path, quorum_n=2, certifiers=["alice", "bob", "carol"])
        assert approve_skill("deploy", tmp_path, certifier="alice") is None
        assert _certified(tmp_path) == []
        assert _drafts(tmp_path) == ["deploy.md"]

    def test_second_approval_seals(self, tmp_path):
        _write_draft(tmp_path, quorum_n=2, certifiers=["alice", "bob", "carol"])
        approve_skill("deploy", tmp_path, certifier="alice")
        target = approve_skill("deploy", tmp_path, certifier="bob")
        assert target is not None and target.exists()
        assert _certified(tmp_path) == ["deploy.md"]
        assert _drafts(tmp_path) == []

    def test_status_reports_progress(self, tmp_path):
        _write_draft(tmp_path, quorum_n=2, certifiers=["alice", "bob", "carol"])
        assert quorum.status("deploy.md", tmp_path) == (0, 2, [])
        approve_skill("deploy", tmp_path, certifier="alice")
        have, need, who = quorum.status("deploy.md", tmp_path)
        assert (have, need) == (1, 2)
        assert [a["certifier"] for a in who] == ["alice"]

    def test_same_certifier_twice_is_not_two_approvals(self, tmp_path):
        _write_draft(tmp_path, quorum_n=2, certifiers=["alice", "bob", "carol"])
        approve_skill("deploy", tmp_path, certifier="alice")
        with pytest.raises(ValueError, match="already approved"):
            approve_skill("deploy", tmp_path, certifier="alice")
        assert _certified(tmp_path) == []

    def test_approver_outside_the_named_set_is_refused(self, tmp_path):
        _write_draft(tmp_path, quorum_n=2, certifiers=["alice", "bob", "carol"])
        with pytest.raises(ValueError, match="not a named certifier"):
            approve_skill("deploy", tmp_path, certifier="mallory")
        assert read_log(tmp_path) == []

    def test_anonymous_approval_is_refused_under_quorum(self, tmp_path, monkeypatch):
        monkeypatch.delenv("PRAXIS_IDENTITY", raising=False)
        _write_draft(tmp_path, quorum_n=2, certifiers=["alice", "bob", "carol"])
        with pytest.raises(ValueError, match="PRAXIS_IDENTITY"):
            approve_skill("deploy", tmp_path, certifier=None)

    def test_editing_the_draft_invalidates_earlier_approvals(self, tmp_path):
        path = _write_draft(tmp_path, quorum_n=2, certifiers=["alice", "bob", "carol"])
        approve_skill("deploy", tmp_path, certifier="alice")
        path.write_text(path.read_text(encoding="utf-8") + "\n- smuggled step\n",
                        encoding="utf-8")
        assert quorum.status("deploy.md", tmp_path)[0] == 0
        assert approve_skill("deploy", tmp_path, certifier="bob") is None


class TestAttribution:
    """Clause 3: each approval is independently attributable."""

    def test_each_approval_is_its_own_log_entry(self, tmp_path):
        _write_draft(tmp_path, quorum_n=2, certifiers=["alice", "bob", "carol"])
        approve_skill("deploy", tmp_path, certifier="alice")
        approve_skill("deploy", tmp_path, certifier="bob")
        entries = read_log(tmp_path)
        approvals = [e for e in entries if e["event"] == "approve"]
        assert [e["certifier"] for e in approvals] == ["alice", "bob"]
        assert len({e["hash"] for e in approvals}) == 2
        assert [e["seq"] for e in approvals] == [0, 1]
        assert entries[-1]["event"] == "certify"
        assert verify_log(entries) == []

    def test_the_sealed_file_names_every_approver(self, tmp_path):
        _write_draft(tmp_path, quorum_n=2, certifiers=["alice", "bob", "carol"])
        approve_skill("deploy", tmp_path, certifier="alice")
        target = approve_skill("deploy", tmp_path, certifier="bob")
        md = target.read_text(encoding="utf-8")
        assert "alice" in md and "bob" in md
        assert quorum.approvals_in(md) == ["alice", "bob"]
        # and the policy it satisfied travels with it
        assert quorum.required(md) == 2

    def test_the_brain_seal_binds_all_approvals(self, tmp_path):
        store = tmp_path / "skills"
        _write_draft(store, quorum_n=2, certifiers=["alice", "bob", "carol"])
        approve_skill("deploy", store, certifier="alice")
        approve_skill("deploy", store, certifier="bob")
        brain_dir = tmp_path / "brain"
        write_artifact(
            brain_dir,
            workspace_id="ws1",
            workspace_name="ws",
            repositories=[RepositorySource(id="backend", source_commit="abc")],
            entities=[], claims=[], relationships=[],
            skills=collect_certified(store),
            transparency=sealed_bytes(store),
        )
        loaded = load_artifact(brain_dir, verify=True)
        sealed = (loaded.brain_dir / "skills" / "deploy.md").read_text(encoding="utf-8")
        assert quorum.approvals_in(sealed) == ["alice", "bob"]
        # tamper with one approver -> the seal fails closed
        (loaded.brain_dir / "skills" / "deploy.md").write_text(
            sealed.replace("bob", "trudy"), encoding="utf-8")
        with pytest.raises(Exception):
            load_artifact(brain_dir, verify=True)


class TestSingleCertifierUnchanged:
    """Clause 4: the ADR-0009 single-approver path must not move."""

    def test_no_quorum_frontmatter_certifies_on_one_approval(self, tmp_path):
        _write_draft(tmp_path)
        target = approve_skill("deploy", tmp_path, certifier="alice")
        assert target is not None and target.exists()
        assert _certified(tmp_path) == ["deploy.md"]

    def test_single_path_logs_certify_only(self, tmp_path):
        _write_draft(tmp_path)
        approve_skill("deploy", tmp_path, certifier="alice")
        assert [e["event"] for e in read_log(tmp_path)] == ["certify"]

    def test_single_path_still_allows_anonymous(self, tmp_path, monkeypatch):
        monkeypatch.delenv("PRAXIS_IDENTITY", raising=False)
        _write_draft(tmp_path)
        assert approve_skill("deploy", tmp_path, certifier=None) is not None

    def test_quorum_of_one_is_the_single_path(self, tmp_path):
        _write_draft(tmp_path, quorum_n=1)
        target = approve_skill("deploy", tmp_path, certifier="alice")
        assert target is not None and target.exists()

    def test_uncited_step_still_refused_before_any_approval_is_recorded(self, tmp_path):
        _write_draft(tmp_path, quorum_n=2, certifiers=["alice", "bob"])
        path = tmp_path / "drafts" / "deploy.md"
        path.write_text(path.read_text(encoding="utf-8") + "\n- x\n  — [uncited]\n",
                        encoding="utf-8")
        with pytest.raises(ValueError, match="uncited"):
            approve_skill("deploy", tmp_path, certifier="alice")
        assert read_log(tmp_path) == []
