//! Runs the Rust substring-check over the probe batch — ADR-0015 gate clause 3.
//!
//! Usage: faithcheck-cli <batch.json> <decisions.json>
//! Emits a JSON array indexed by case id, so the Python side compares decisions
//! rather than trusting a matching count.
use std::{env, fs, process};

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() != 3 {
        eprintln!("usage: faithcheck-cli <batch.json> <decisions.json>");
        process::exit(2);
    }
    let batch: serde_json::Value =
        serde_json::from_str(&fs::read_to_string(&args[1]).expect("read batch")).expect("parse batch");
    let cases = batch["cases"].as_array().expect("cases array");

    let mut decisions = vec![false; cases.len()];
    for case in cases {
        let id = case["id"].as_u64().expect("id") as usize;
        let claim = case["claim"].as_str().expect("claim");
        let chunk = case["chunk"].as_str().expect("chunk");
        decisions[id] = zkfaith_core::is_faithful(claim, chunk);
    }
    fs::write(&args[2], serde_json::to_string(&decisions).unwrap()).expect("write decisions");
}
