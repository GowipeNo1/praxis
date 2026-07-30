//! ADR-0015 gate clause 1 — the verifier, holding no evidence.
//!
//! Inputs: the receipt, the public claim texts, and the pinned image id. No
//! source access, no re-run of the compilation. Exit 0 = accepted, 1 = rejected.
use std::{collections::HashMap, env, fs, process};

use risc0_zkvm::{sha::Digest, Receipt};

fn main() {
    let mut args: HashMap<String, String> = HashMap::new();
    let raw: Vec<String> = env::args().skip(1).collect();
    let mut it = raw.iter();
    while let (Some(flag), Some(value)) = (it.next(), it.next()) {
        args.insert(flag.trim_start_matches("--").to_string(), value.clone());
    }
    let (Some(rp), Some(cp), Some(ip)) =
        (args.get("receipt"), args.get("claims"), args.get("image-id"))
    else {
        eprintln!("usage: verifier --receipt R --claims C --image-id I");
        process::exit(2);
    };

    let words: Vec<u32> = match fs::read_to_string(ip).ok().and_then(|s| serde_json::from_str(&s).ok()) {
        Some(w) => w,
        None => reject("unreadable image id"),
    };
    let Ok(words): Result<[u32; 8], _> = <[u32; 8]>::try_from(words) else {
        reject("image id is not 8 words")
    };
    let image_id = Digest::from(words);
    let receipt: Receipt = match fs::read(rp).ok().and_then(|b| bincode::deserialize(&b).ok()) {
        Some(r) => r,
        None => reject("receipt does not deserialize"),
    };
    if let Err(e) = receipt.verify(image_id) {
        reject(&format!("proof invalid: {e}"));
    }
    let proved: Vec<(String, [u8; 32])> = match receipt.journal.decode() {
        Ok(j) => j,
        Err(e) => reject(&format!("journal does not decode: {e}")),
    };

    let public: Vec<String> = match fs::read_to_string(cp).ok().and_then(|s| serde_json::from_str(&s).ok())
    {
        Some(c) => c,
        None => reject("claims file unreadable"),
    };
    if proved.len() != public.len() {
        reject(&format!("proof covers {} claims, {} supplied", proved.len(), public.len()));
    }
    for (i, (proved_text, _evidence_digest)) in proved.iter().enumerate() {
        if *proved_text != public[i] {
            reject(&format!("claim {i} was altered after proving"));
        }
    }
    println!("ACCEPTED: {} claims proved verbatim against sealed evidence", proved.len());
}

fn reject(why: &str) -> ! {
    eprintln!("REJECTED: {why}");
    process::exit(1);
}
