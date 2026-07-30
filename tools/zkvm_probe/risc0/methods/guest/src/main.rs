//! The proved statement (ADR-0015, scope item 1 — the substring-check, nothing else):
//!
//!   "I held a source text whose SHA-256 is D, and this claim string occurs in it
//!    verbatim."
//!
//! The source text is a private input and is never committed. The journal carries
//! only (claim, digest-of-source) pairs, so a verifier learns the claim it already
//! has and a commitment to evidence it never sees.
use risc0_zkvm::guest::env;
use risc0_zkvm::sha::{Impl, Sha256};

fn main() {
    let pairs: Vec<(String, String)> = env::read();
    let mut journal: Vec<(String, [u8; 32])> = Vec::with_capacity(pairs.len());
    for (claim, source) in pairs {
        assert!(
            zkfaith_core::is_faithful(&claim, &source),
            "unfaithful claim — no receipt is produced"
        );
        let digest = *Impl::hash_bytes(source.as_bytes());
        journal.push((claim, digest.as_bytes().try_into().unwrap()));
    }
    env::commit(&journal);
}
