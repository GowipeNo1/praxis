"""S-IN3d — ADR-0015 zkVM compilation probe: the eval gate, baselined RED first.

ADR-0015's gate, verbatim, is three clauses:

1. A verifier (given only the receipt + the public claim text, no source access)
   accepts a genuine receipt and rejects a tampered one (claim text altered
   post-proof).
2. Proving time and receipt size measured on a representative batch (reuse the
   cached ruff corpus already used for the ADR-0001/0002 evals) — recorded, not
   assumed.
3. The Rust reimplementation of the substring-check is itself faithfulness-tested
   against the existing Python implementation's behaviour on the same corpus
   (same accept/reject decisions).

Clause 3 needs no zkVM and runs anywhere cargo does. Clauses 1 and 2 need the
RISC Zero toolchain, which does not build on Windows — they run through WSL and
are skipped (loudly, never silently passed) when it is absent.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
BATCH = ROOT / "evals" / "zkvm_substring_batch.json"
RESULT = ROOT / "evals" / "zkvm_probe_result.json"
RECEIPT_DIR = ROOT / "evals" / "zkvm_receipt"
CRATE = ROOT / "tools" / "zkvm_probe"
RISC0 = CRATE / "risc0"

WSL = shutil.which("wsl")
needs_wsl = pytest.mark.skipif(WSL is None, reason="RISC Zero toolchain lives in WSL")


def _wsl_path(p: Path) -> str:
    drive, rest = str(p).split(":", 1)
    return f"/mnt/{drive.lower()}{rest.replace(chr(92), '/')}"


def _wsl(script: str, timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run(
        [WSL, "-d", "Ubuntu", "--", "bash", "-lc",
         "export PATH=$HOME/.risc0/bin:$HOME/.cargo/bin:/usr/local/bin:/usr/bin:/bin; " + script],
        capture_output=True, text=True, timeout=timeout,
    )


@pytest.fixture(scope="session")
def batch() -> dict:
    assert BATCH.exists(), f"probe batch missing — run tools/zkvm_batch.py ({BATCH})"
    return json.loads(BATCH.read_text(encoding="utf-8"))


# ── clause 3: the Rust check decides exactly what the Python check decides ────

def test_batch_is_a_bounded_sample_of_the_real_ruff_corpus(batch):
    s = batch["sampling"]
    assert s["source"].endswith("data/cache/ruff")
    assert s["chunks_scanned"] > 0 and s["claims_available"] > 0
    # probe-before-scale: what was taken and what was left is recorded, not implied
    assert s["genuine_taken"] <= s["claims_available"]
    assert s["dropped"] == s["claims_available"] - s["genuine_taken"]
    assert len(batch["cases"]) == s["genuine_taken"] + s["mutations"]


def test_batch_covers_accepts_rejects_and_unicode(batch):
    kinds = {c["kind"] for c in batch["cases"]}
    assert {"genuine", "one_char_altered", "truncated_chunk", "foreign_chunk",
            "whitespace_collapsed", "case_folded", "unicode_nfd"} <= kinds
    assert any(c["expected"] for c in batch["cases"])
    assert any(not c["expected"] for c in batch["cases"])
    assert any(not c["claim"].isascii() or not c["chunk"].isascii() for c in batch["cases"])


def test_python_reference_decides_the_labelled_way(batch):
    """The label IS the Python kernel's decision (ADR-0001: `claim.object in chunk.text`)."""
    for c in batch["cases"]:
        assert (c["claim"] in c["chunk"]) is c["expected"], f"mislabelled case {c['id']}"


@pytest.mark.skipif(shutil.which("cargo") is None, reason="cargo not installed")
def test_rust_substring_check_matches_python_on_every_case(batch, tmp_path):
    out = tmp_path / "decisions.json"
    r = subprocess.run(
        ["cargo", "run", "--quiet", "--release", "-p", "faithcheck-cli", "--",
         str(BATCH), str(out)],
        cwd=CRATE, capture_output=True, text=True, timeout=900,
    )
    assert r.returncode == 0, f"cargo run failed:\n{r.stdout}\n{r.stderr}"
    rust = json.loads(out.read_text(encoding="utf-8"))
    assert len(rust) == len(batch["cases"])
    disagreements = [
        c["id"] for c in batch["cases"]
        if rust[c["id"]] != (c["claim"] in c["chunk"])
    ]
    assert not disagreements, f"Rust and Python disagree on {disagreements}"


# ── clause 2: proving time and receipt size are measured numbers ──────────────

@needs_wsl
def test_proving_cost_is_measured_not_assumed():
    assert RESULT.exists(), "no recorded probe result — run tools/zkvm_probe/run_probe.sh"
    res = json.loads(RESULT.read_text(encoding="utf-8"))
    assert res["batch_sha256"] == _sha256(BATCH)
    assert res["dev_mode"] is False, "a dev-mode receipt proves nothing"
    assert res["proving_seconds"] > 0
    assert res["receipt_bytes"] > 0
    assert res["claims_proved"] > 0
    assert res["cycles"] > 0
    assert res["toolchain"] and res["host"]


# ── clause 1: the verifier accepts genuine, rejects tampered — no source ──────

@needs_wsl
def test_verifier_accepts_the_genuine_receipt():
    r = _verify(RECEIPT_DIR / "public_claims.json")
    assert r.returncode == 0, f"genuine receipt rejected:\n{r.stdout}\n{r.stderr}"


@needs_wsl
def test_verifier_rejects_claim_text_altered_after_proving(tmp_path):
    claims = json.loads((RECEIPT_DIR / "public_claims.json").read_text(encoding="utf-8"))
    claims[0] = claims[0].replace("must", "may", 1) if "must" in claims[0] else claims[0] + "!"
    tampered = tmp_path / "tampered.json"
    tampered.write_text(json.dumps(claims), encoding="utf-8")
    r = _verify(tampered)
    assert r.returncode == 1, f"tampered claim accepted:\n{r.stdout}\n{r.stderr}"


@needs_wsl
def test_verifier_rejects_a_corrupted_receipt(tmp_path):
    raw = bytearray((RECEIPT_DIR / "receipt.bin").read_bytes())
    raw[len(raw) // 2] ^= 0xFF
    bad = tmp_path / "receipt.bin"
    bad.write_bytes(raw)
    r = _verify(RECEIPT_DIR / "public_claims.json", receipt=bad)
    assert r.returncode == 1, f"corrupted receipt accepted:\n{r.stdout}\n{r.stderr}"


@needs_wsl
def test_verifier_rejects_a_consistently_rewritten_receipt(tmp_path):
    """The thorough lie: journal AND public claims rewritten together, same length.

    Nothing but the proof itself can catch this — the equality check passes.
    """
    claims = json.loads((RECEIPT_DIR / "public_claims.json").read_text(encoding="utf-8"))
    original = claims[0]
    swapped = original.replace("e", "3", 1)
    assert swapped != original and len(swapped) == len(original)

    raw = (RECEIPT_DIR / "receipt.bin").read_bytes()
    # the receipt carries the journal twice (raw + inside the claim digest input)
    assert raw.count(original.encode()) >= 1, "claim text not found in the receipt"
    receipt = tmp_path / "receipt.bin"
    receipt.write_bytes(raw.replace(original.encode(), swapped.encode()))

    claims[0] = swapped
    lying_claims = tmp_path / "claims.json"
    lying_claims.write_text(json.dumps(claims), encoding="utf-8")

    r = _verify(lying_claims, receipt=receipt)
    assert r.returncode == 1, f"rewritten receipt accepted:\n{r.stdout}\n{r.stderr}"
    assert "proof invalid" in r.stderr, f"rejected for the wrong reason: {r.stderr}"


@needs_wsl
def test_verifier_never_reads_the_source_chunks():
    """'Without seeing the source' is the whole claim — assert it mechanically."""
    src = (RISC0 / "verifier" / "src" / "main.rs").read_text(encoding="utf-8")
    assert "chunk" not in src.lower(), "verifier references chunk text"
    assert "batch" not in src.lower(), "verifier reaches for the corpus"
    assert BATCH.name not in src, "verifier reads the source corpus file"
    listed = {p.name for p in RECEIPT_DIR.iterdir()}
    assert listed == {"receipt.bin", "public_claims.json", "image_id.txt"}, listed


def _verify(claims: Path, receipt: Path | None = None) -> subprocess.CompletedProcess:
    receipt = receipt or (RECEIPT_DIR / "receipt.bin")
    return _wsl(
        f"cd {_wsl_path(RISC0)} && cargo run --quiet --release -p verifier -- "
        f"--receipt {_wsl_path(receipt)} --claims {_wsl_path(claims)} "
        f"--image-id {_wsl_path(RECEIPT_DIR / 'image_id.txt')}"
    )


def _sha256(p: Path) -> str:
    import hashlib
    return hashlib.sha256(p.read_bytes()).hexdigest()
