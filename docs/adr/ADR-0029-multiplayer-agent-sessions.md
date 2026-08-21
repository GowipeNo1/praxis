# ADR-0029: Real-Time Multiplayer Agent Sessions & Collaborative Steering

**Status:** Accepted  
**Date:** 2026-08-21  
**Deciders:** Prabhakaran S.  

---

## 1. Context & Problem Statement

Historically, working with AI coding agents has been a strictly single-player experience. An engineer opens a private chat terminal, enters a prompt, and waits for a response. If a long-running agent task (such as a multi-component codebase migration or security patch) takes hours or days, team members are completely isolated from the execution loop. The only current mechanism for sharing is sending a static, read-only transcript URL after the task is finished.

This single-player constraint creates critical bottlenecks in engineering teams:
1. **Zero Real-Time Visibility:** Team leads and security reviewers cannot drop in to watch complex agent execution live.
2. **Coarse Error Recovery:** If an agent drifts off-track 20 minutes into a migration, the user must wait or abort the entire task rather than redirecting it mid-flight.
3. **Siloed Human Approval:** Human certification (ADR-0009) is limited to the single engineer running the local terminal.

---

## 2. Decision: Multiplayer Agent Sessions as Default (`MultiplayerSession`)

We establish **Multiplayer Agent Sessions** as the **DEFAULT session model across Praxis** (superseding legacy single-player isolated sessions). Every `session.create` call now initializes a collaborative, multi-presence session with real-time steering, driver handoff, and live co-certification over a hash-chained Merkle event log.


```
                  ┌─────────────────────────────────────┐
                  │    Collaborator 1 (Owner/Driver)    │
                  └──────────────────┬──────────────────┘
                                     │
                                     ▼
 ┌───────────────────────────────────────────────────────────────────────┐
 │               LIVE MULTIPLAYER SESSION (session_id)                   │
 │                                                                       │
 │  Event Stream: Prompt → ToolExec → Steer → Approve → Handoff          │
 │  Merkle Hash Chain: event_hash = SHA256(prev_hash : type : actor ...) │
 └───────▲───────────────────────────▲───────────────────────────▲───────┘
         │                           │                           │
         │                           │                           │
┌────────┴───────────┐     ┌─────────┴──────────┐     ┌──────────┴──────────┐
│ Collaborator 2     │     │ Collaborator 3     │     │ Security Reviewer   │
│ (Live Steer Input) │     │ (Driver Handoff)   │     │ (Co-Certifier)      │
└────────────────────┘     └────────────────────┘     └─────────────────────┘
```

### Core Architecture Specifications

1. **Multi-Actor Presence & Per-User Authentication (ADR-0007):**
   - Each participant authenticates via GitHub OAuth (`issue_session` / `verify_session`).
   - The session tracks active participants, their assigned roles (`owner`, `collaborator`, `approver`, `observer`), and presence heartbeat (`last_seen`).

2. **Mid-Flight Steering (`multiplayer_steer`):**
   - Any authorized collaborator can inject a live `STEER_INSTRUCTION` event while the agent is executing.
   - The agent runtime ingests steering events as high-priority constraints without aborting the conversation context.

3. **Driver Handoff (`multiplayer_handoff`):**
   - Primary control of prompt dispatch can be transferred seamlessly between team members (`active_driver`), allowing shift handoffs or expert intervention.

4. **Live Human Co-Certification (`multiplayer_approve`):**
   - When an agent extracts a candidate rule mid-task, any present reviewer can inspect the verbatim source quote inline and execute live certification, stamping `approved_by` (ADR-0009) directly into the frontmatter.

5. **Hash-Chained Merkle Audit Log:**
   - Every event (`SESSION_CREATED`, `PARTICIPANT_JOINED`, `STEER_INSTRUCTION`, `LIVE_CERTIFICATION_APPROVED`, `DRIVER_HANDOFF`) is cryptographically appended to a hash chain:
     $$\text{event\_hash} = \text{SHA-256}(\text{prev\_hash} \parallel \text{event\_type} \parallel \text{actor} \parallel \text{payload} \parallel \text{timestamp})$$

---

## 3. Consequences & Moat Expansion

- **From Single-Player Box to Shared Enterprise Asset:** Transforms Praxis from a local terminal tool into a collaborative engineering control plane where teams co-steer agents.
- **Auditability:** Complete, tamper-evident audit log of every human interaction (who prompted, who redirected, who certified).
- **Zero-Trust Security:** Retains all Praxis invariants (Select-Not-Generate ADR-0001, Merkle tree sealing ADR-0021).
