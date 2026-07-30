//! ADR-0015 probe host: prove the substring-check over the batch, record the cost.
//!
//! Usage: host <batch.json> <out-dir> <result.json> [limit]
//!
//! Writes out-dir/{receipt.bin, public_claims.json, image_id.txt} — the three
//! things a third party gets. The source texts stay here and are never written.
use std::{env, fs, path::PathBuf, time::Instant};

use methods::{GUEST_ELF, GUEST_ID};
use risc0_zkvm::{default_prover, ExecutorEnv, Receipt};
use sha2::{Digest as _, Sha256};

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 4 {
        eprintln!("usage: host <batch.json> <out-dir> <result.json> [limit]");
        std::process::exit(2);
    }
    let batch_path = PathBuf::from(&args[1]);
    let out_dir = PathBuf::from(&args[2]);
    let result_path = PathBuf::from(&args[3]);
    let limit: usize = args.get(4).and_then(|s| s.parse().ok()).unwrap_or(usize::MAX);

    let raw = fs::read(&batch_path).expect("read batch");
    let batch_sha256 = hex::encode(Sha256::digest(&raw));
    let batch: serde_json::Value = serde_json::from_slice(&raw).expect("parse batch");

    // Only the genuine, accepted pairs are proved: a receipt is an assertion that
    // the invariant HELD, so a rejected pair has no receipt to produce by design.
    let pairs: Vec<(String, String)> = batch["cases"]
        .as_array()
        .expect("cases")
        .iter()
        .filter(|c| c["kind"] == "genuine" && c["expected"] == true)
        .take(limit)
        .map(|c| {
            (
                c["claim"].as_str().unwrap().to_string(),
                c["chunk"].as_str().unwrap().to_string(),
            )
        })
        .collect();
    let source_bytes: usize = pairs.iter().map(|(_, s)| s.len()).sum();
    println!("proving {} claims over {} source bytes", pairs.len(), source_bytes);

    let dev_mode = env::var("RISC0_DEV_MODE").map(|v| v != "0" && !v.is_empty()).unwrap_or(false);
    let exec = ExecutorEnv::builder().write(&pairs).unwrap().build().unwrap();

    let started = Instant::now();
    let info = default_prover().prove(exec, GUEST_ELF).expect("prove");
    let proving_seconds = started.elapsed().as_secs_f64();

    let receipt: Receipt = info.receipt;
    receipt.verify(GUEST_ID).expect("self-verify");
    let journal: Vec<(String, [u8; 32])> = receipt.journal.decode().expect("decode journal");
    assert_eq!(journal.len(), pairs.len());

    let receipt_bytes = bincode::serialize(&receipt).expect("serialize receipt");
    fs::create_dir_all(&out_dir).unwrap();
    fs::write(out_dir.join("receipt.bin"), &receipt_bytes).unwrap();
    fs::write(
        out_dir.join("public_claims.json"),
        serde_json::to_string_pretty(&journal.iter().map(|(c, _)| c).collect::<Vec<_>>()).unwrap(),
    )
    .unwrap();
    // the pinned program identity, as the 8 words the verifier feeds back in
    fs::write(out_dir.join("image_id.txt"), serde_json::to_string(&GUEST_ID).unwrap()).unwrap();

    let result = serde_json::json!({
        "adr": "ADR-0015",
        "batch_sha256": batch_sha256,
        "claims_proved": pairs.len(),
        "source_bytes": source_bytes,
        "proving_seconds": proving_seconds,
        "receipt_bytes": receipt_bytes.len(),
        "journal_bytes": receipt.journal.bytes.len(),
        "cycles": info.stats.total_cycles,
        "user_cycles": info.stats.user_cycles,
        "segments": info.stats.segments,
        "dev_mode": dev_mode,
        "toolchain": std::env::var("PROBE_TOOLCHAIN").unwrap_or_else(|_| "unrecorded".into()),
        "host": std::env::var("PROBE_HOST").unwrap_or_else(|_| "unrecorded".into()),
    });
    fs::write(&result_path, serde_json::to_string_pretty(&result).unwrap()).unwrap();
    println!("{}", serde_json::to_string_pretty(&result).unwrap());
}
