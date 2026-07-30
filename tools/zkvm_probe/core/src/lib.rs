//! ADR-0015 probe: the ADR-0001 faithfulness invariant, reimplemented for the zkVM.
//!
//! The Python kernel's whole invariant is `claim.object in chunk.text`. Python's
//! `in` compares code points; Rust's `contains` compares UTF-8 bytes — equivalent
//! for substring search, because UTF-8 is self-synchronising (no encoded character
//! is a proper suffix/prefix of another's byte sequence). `tests/test_zkvm_probe.py`
//! holds that equivalence to the real corpus rather than to this comment.
#![no_std]

pub fn is_faithful(claim: &str, chunk: &str) -> bool {
    chunk.contains(claim)
}

#[cfg(test)]
mod tests {
    use super::is_faithful;

    #[test]
    fn verbatim_span_accepted_near_miss_rejected() {
        assert!(is_faithful("we always cut from main", "> we always cut from main.\n"));
        assert!(!is_faithful("we always cut from maim", "> we always cut from main.\n"));
        assert!(is_faithful("", "anything"), "python: '' in s is True");
        assert!(is_faithful("é gé", "caf\u{e9} g\u{e9}n"), "multi-byte span");
        assert!(!is_faithful("e\u{301}", "\u{e9}"), "NFD is not a substring of NFC");
    }
}
