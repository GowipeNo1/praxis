# ADR-0014 — Session state lives outside the seal (S-P1)

**Status:** Accepted (2026-07-27) — implemented as S-P1.
**Amends:** ADR-0003 (served skills sealed in the brain hash) — clarifies the seal's boundary. Does not weaken it.
**Numbering note:** named "ADR-0013" in the S-P1 sprint definition; shifted by one because ADR-0012/0013 were taken the same day. See ADR-0013.

## Context

`brain/sessions.py` wrote conversation sessions to `.sessions/` **inside** `brain_dir`. `brain/artifact.py`'s `_collect_hashable_files` excludes only `manifest.json` and `.git/` from the brain hash. Two failures follow mechanically, and both were confirmed by direct read rather than inferred:

1. **The first `session.create` breaks the next server start.** A session file lands inside the hashed set, so `load_artifact(verify=True)` computes a hash that no longer matches the manifest and raises `BrainError`. A conversation tool bricked the artifact it was having a conversation about.
2. **`praxis build` deletes every session.** `write_artifact`'s stale-file GC unlinks anything under `brain_dir` that is not in the new file set — which is every session.

These are not two bugs. They are one category error: **a sealed artifact is immutable by definition, and mutable conversation state never belonged inside it.** The seal's entire purpose is that served ⇔ certified ⇔ hashed; a directory that changes on every message cannot be inside a hash that must not change.

Two further problems were found in the same module while confirming the above:

3. **Writes were not atomic.** `_save_session` was a plain `write_text`, with no lock. Under the threaded gateway, two concurrent appends to one session interleave, and a crash mid-write truncates the file.
4. **Sessions carried no identity at all.** On the gateway every member of a workspace shares one unpack directory, so `session.list` and `session.messages` returned **every member's sessions to every member**. For a product whose pitch is governed multiplayer, cross-member conversation reads are the first thing a partner's security review finds.

## Decision

**1. Sessions live outside `brain_dir`.** They are sibling state, not artifact content: the brain directory holds only what the hash covers. The seal is therefore unchanged in definition and now correct in practice — `session.create` cannot alter `brain_hash`, and `praxis build` cannot delete a session.

**2. The seal's boundary is stated positively.** `brain_dir` contains exactly the compiled artifact: manifest, claims, nodes, edges, skills, decisions. Any mutable runtime state — sessions today, anything session-shaped later — lives outside it. This is the rule ADR-0003 assumed and never wrote down.

**3. Session writes are atomic, reusing the pattern that already exists.** `cloud/store.py:AuthStore` already does lock + temp sibling + `os.replace` (atomic on POSIX and Windows). Sessions use that same pattern rather than a second hand-rolled one.

**4. Sessions are partitioned by actor.** A session records who created it, and list/get/messages/add_message only reach sessions belonging to the calling actor. Locally that is the machine's own identity; on the gateway it is the authenticated session subject. A member cannot read another member's conversation.

## Consequences

- `session.create` → `praxis mcp` no longer raises `BrainError`. A session survives `praxis build`.
- The gateway stops leaking conversation history across workspace members.
- Sessions become genuinely per-actor state, which is the primitive S-M1 (who executed) and S-M3 (attach to a running session) both need — built once, here, rather than three times.
- **Honest ceiling — no migration.** Sessions written by an earlier build sit inside a `brain_dir` that is about to be rebuilt, are at most seven days from expiry, and are conversation scratch rather than compiled knowledge. They are not migrated; they are left where they are and aged out. Writing a migration for state whose own module already expires it would be work with no beneficiary.
- **Honest ceiling — partitioning is isolation, not secrecy.** A caller with filesystem access to the sessions directory can read any file in it, exactly as before. The partition prevents one *member* reading another member's sessions **through the tool surface** — which is the boundary the gateway actually enforces. Encryption at rest is a different decision and is not made here.
