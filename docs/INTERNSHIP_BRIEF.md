# Praxis — Project Brief for Academic Collaboration

*Prepared for the Head of Department, Computer Science. Last updated 2026-07-31.*

**Purpose of this document.** To describe what we are building, how far along it is, and
what an intern from the department would actually work on. Every figure below is measured
in our own repository and reproducible from a checked-in test — including the results that
went against us, which are reported here for the same reason they are reported internally.

---

## 1. The problem, in plain terms

AI coding agents are now given write access to real production codebases. When an agent
proposes a change, it draws on whatever it can infer from the code in front of it — but a
software team's actual rules live somewhere else entirely: in pull-request discussions,
design documents, architecture decisions, and the heads of the people who have been there
longest. The agent cannot see any of that, so it guesses.

The dangerous part is not that it guesses. It is that **a guess and a genuine team
convention look identical at the point of execution.** Nothing in the pipeline can tell
them apart, and the defect is invisible downstream.

## 2. What we are building

A compiler that turns a team's scattered knowledge into rules an AI agent can execute —
where every rule carries proof of where it came from and who approved it.

The pipeline is: **ingest → extract → judge → distill → certify → seal → serve.**

Concretely: connectors pull in GitHub, GitLab and Bitbucket discussions, Slack exports,
Confluence and Jira content, local documents and git history. An extractor pulls out
*claims*. A distiller composes a skill file per topic out of nothing but those claims. A
named human approves it. The result is sealed into a hash-verified artifact and served to
whatever agent the team already uses (Claude Code, Cursor, and similar) over a standard
protocol.

### The idea that makes it different

Most systems in this space generate a summary and hope it is faithful. We do not allow
generation at all in the load-bearing stage.

**Every claim must be a verbatim substring of its source text.** Not a paraphrase, not a
summary — an exact span, carrying a permalink to the line it came from. If a candidate
claim is not a literal substring of real evidence, it is not emitted. This is checked
mechanically, and the check runs in continuous integration as a build gate: the build fails
rather than shipping an unfaithful claim.

That single constraint has a useful consequence. Because every unit in the artifact is
*selected* rather than *written*, one hash comparison at the receiving end is sufficient to
establish that what is served equals what a human certified equals what the evidence
actually says. A system whose stages may generate cannot make that argument — it would need
to re-verify content, not just integrity.

The property is also **model-independent**. It holds regardless of which language model is
used, or whether one is used at all, because it is a string containment test rather than a
judgment.

### Why this is a computer-science problem and not a wrapper

Three things have to hold simultaneously, and they pull against each other:

1. **Faithfulness** — the output must be provably traceable to a source.
2. **Usefulness** — a rule nobody can act on is worthless, so extraction must find the real
   conventions buried in thousands of messages of ordinary discussion.
3. **Privacy** — a company's source code and internal discussion must not leave its own
   machines, which rules out sending the interesting parts to a hosted model.

Optimising any one of these degrades the others. That tension is where the actual research
sits, and §5 lists the specific open questions it produces.

---

## 3. Current stage — honestly

**Stage: working system, pre-customer.** The full pipeline runs end to end. It is not a
prototype in the sense of a demo script; it is not a product in the sense of having users.

### What is built and verified

| | |
|---|---|
| Source files / test files | 97 / 59 |
| Tests passing | 597 (compiler, 2026-08-02), 1,217 (client, 2026-08-02) |
| Faithfulness invariant suite | 38/38, run against real data, enforced as a commit gate |
| Architecture decision records | 24 |
| Connectors implemented | 8 |

- **Proven on public data we do not control:** 40 discussion threads from the
  `astral-sh/ruff` project (992 conversational turns) compiled into 342 evidence-cited
  claims across 38 topics, each claim verbatim from its source with a working permalink.
- **A certified rule executed by a real agent** over the standard protocol, citing clickable
  source links back to the original project.
- **Tamper-evidence works:** a rule edited or inserted after the build fails the seal and is
  never served. Additionally, each served answer can carry a cryptographic inclusion proof,
  verifiable by a small standalone script that does not import our own code.
- **A hosted gateway is deployed** on Google Cloud Run with per-user authentication;
  compilation stays on the user's machine and the gateway performs no model inference.
- **Team sharing works** — an owner certifies a rule, teammates' agents execute it, and
  access can be granted and revoked.
- **Scale:** one real internal knowledge base compiled to over 190,000 claims.

### What is not done

- **No paying users and no confirmed active users.** The system has been sent to one
  prospective design partner; installation and usage have not been verified, and we do not
  describe them as onboarded.
- **Extraction quality does not survive a change of corpus.** This is the central open
  problem and is quantified in §5.1.
- **Several connectors have been tested against faithful simulations of the vendors' APIs
  rather than against live accounts.** They are correct against the documented message
  shapes; that is protocol correctness, not integration correctness, and we distinguish the
  two in writing.
- **No commercial layer** — no billing, and the storage layer is single-tenant by design.

### Research results, including the negative ones

We ran four bounded research probes over the past week. **Three failed their own
pre-registered success criteria**, and we publish all four with their numbers. In a
research context these are the more interesting outcomes, and each has a labelled test set
an intern could pick up on day one:

| Probe | Question | Result |
|---|---|---|
| Policy filtering | Can a deterministic filter decide whether an outbound payload is sensitive? | **No.** 0.786 precision on a labelled set; 0.04–0.12 on 190,505 real records. Three classes of sensitive content are structurally invisible to any pattern rule. |
| Structural rule checking | Can we tell from a codebase whether a convention is *in force*? | **No.** 0.700 precision on a held-out project against a 1.000 bar — and provably *no threshold* satisfies both projects tested. |
| Zero-knowledge verification | Can we prove the faithfulness check ran without revealing the source? | **Cryptographically yes, economically no.** ≈5.7 s and ≈11 KB per claim — roughly 12 CPU-days for one realistic knowledge base. |
| Hardware-backed approval | Can a physical security key make an approval non-repudiable? | Implemented and tested; awaiting a physical device to complete the final check. |

---

## 4. Why this suits an internship

**The codebase is disciplined, which matters more than its size.** Every architectural
decision is written down before the code that depends on it. Every feature ships with an
evaluation that was run and failed *before* implementation began, so a student sees the
test-first discipline in its strongest form rather than as an exhortation. Nothing merges
while the correctness gate is red, and there is no mechanism to bypass it.

**Results are recorded honestly, including failures.** A student here will see three
research probes that did not work, written up with their numbers and their causes, and will
learn that this is a normal and publishable outcome rather than something to hide. That is
a difficult lesson to teach in coursework, where the assignment usually has a known answer.

**The work is genuinely at the boundary.** §5 lists open problems, not exercises. Two of
them are, in our assessment, publishable if solved well — and they are unsolved here, not
solved-and-withheld.

**Technologies:** Python throughout, with static analysis (AST, tree-sitter), information
extraction, applied statistics and evaluation methodology, applied cryptography (hash
chains, Merkle trees, signatures), HTTP service work, and local model inference. A student
can go deep in one of these without needing all of them.

---

## 5. What an intern would actually work on

Each of these is a real open item. None is busywork, and none is blocked on anything a
student would be waiting for.

### 5.1 Extraction that survives a change of corpus — *the flagship problem*

Our extractor achieves **0.750 precision** on the project it was tuned against, **0.058** on
a second project, and **0.0** on a third. We have established this is a ceiling rather than
a bug: lexical rules cannot close it, because the false positives are linguistically
identical to real conventions — same modal verbs, same sentence shapes. A statistical
labelling model we already built estimates ~0.92 on a corpus where the true value is 0.058,
so it is confidently wrong rather than merely weak.

**The work:** replace hand-written lexical markers with a learned span-selection approach
that predicts rule boundaries directly. This is early-stage — no implementation exists.

**Suits:** a student interested in NLP or information extraction. **Genuinely publishable
if it works**, and a clean negative result if it does not.

### 5.2 Deciding sensitivity by meaning rather than by pattern

Our filter catches every password *formatted* like a password and misses one *stated in a
sentence*. It cannot recognise content that is confidential by meaning — unannounced
commercial terms, unreleased partner names — nor over-collection from a directory that is
otherwise permitted.

**The work:** a locally-run classifier for these three classes. It must run on the user's
own hardware, because sending the data to a hosted model is precisely the thing the product
promises not to do. Both the labelled set and the 190,505-record baseline are already
checked in, so the evaluation exists before the work starts.

**Suits:** applied machine learning with a hard deployment constraint. Includes a genuinely
interesting sub-question: **one of the three classes may not be a classification problem at
all** — no model can know that a partner name is unreleased, which suggests part of the
problem needs a declaration mechanism rather than inference. Working out which part is
which is real research.

### 5.3 Local model inference as a first-class capability

We currently have no local inference path at all. Adding one unblocks §5.2, improves our
evaluation tier, and turns a privacy guarantee that is currently half-implemented into one
that is fully true.

**The work:** integrate a local runtime behind a clean interface, benchmark candidate
embedding models on our actual corpus rather than on published leaderboards, and measure
the accuracy/latency trade-off on ordinary developer hardware.

**Suits:** a systems-minded student. Concrete, measurable, and highly visible in its impact.

### 5.4 Knowing whether a convention is actually in force

Given a codebase, decide whether a given convention is *currently enforced* — as distinct
from whether any particular file happens to follow it. Our first approach used per-file
adherence statistics and failed: no threshold works across two projects, because one holds a
low-adherence file to the convention and the other does not.

**The work:** find a better signal. Candidates we have recorded but not tried include
per-directory policy declarations, code-owner intent, and reviewer history. The evaluation
harness and a 100-example labelled set already exist.

**Suits:** program analysis or software engineering research. Small, well-defined, and
currently blocking two other pieces of work.

### 5.5 Smaller, well-scoped items

Suitable for a shorter placement or a first few weeks:

- A connector for an additional issue tracker (one exists as a template to follow).
- Making an existing structural analyser reachable from the command line — it works but
  nothing calls it.
- Live integration testing against real vendor APIs, replacing simulated ones.
- Cleaning up several recorded defects, each with a known cause and a known fix.

---

## 6. What a student would take away

- **Evaluation-first engineering.** Writing the test that fails, running it, and only then
  building. Not as a slogan — as the only way work is accepted here.
- **Reporting a negative result properly.** Measuring it, understanding the cause,
  and writing it up so someone else can act on it.
- **Correctness properties that hold by construction**, rather than by care — and the
  difference between the two.
- **Applied cryptography with honest boundaries** — what a hash seal proves, and equally
  what it does not.
- A codebase where every design decision has a written rationale they can read and argue
  with.

---

## 7. Practical matters

**These are for the founder and the department to agree, and are deliberately not asserted
here:** number of interns, duration, in-person or remote arrangements, academic credit,
stipend, and the supervision and reporting the department requires.

Two points the department should know up front:

- **This is proprietary commercial work.** The codebase is not open source and will not be.
  Interns would need a confidentiality and IP agreement, which we will have drawn up
  properly rather than improvised. We are happy for that to be reviewed by the institution.
- **Publication is possible and welcome in principle**, particularly for §5.1 and §5.2,
  which are research problems rather than product features. The specific boundary between
  publishable research and proprietary implementation should be agreed in writing before a
  student starts, not negotiated afterwards.

**Company:** Eldrion. **Product:** Praxis. **Founder:** Prabhakaran S.
**Deployed gateway:** health endpoint is publicly reachable; everything else requires
authentication. A live walkthrough can be arranged.

---

*Prepared to be read in ten minutes. Every claim traces to a file, a test, or a measured
run in our repository — this document is checked into that repository alongside the code it
describes, and the numbers in it are verified by the same suite that gates our commits.*
