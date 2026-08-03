// Generates docs/itnt/pitch_deck.pptx — the same 11 slides as docs/itnt/pitch_deck.html.
// Edit BOTH when a figure changes; the .html is the readable source, this is the editable
// deliverable. Every number here is traceable to a file or test in this repo.
//
//   npm install pptxgenjs
//   node tools/build_pitch_deck.js docs/itnt/pitch_deck.pptx
//
// If pptxgenjs sits in another directory's node_modules, point NODE_PATH at it:
//   NODE_PATH=<dir>/node_modules node tools/build_pitch_deck.js <out.pptx>

const pptxgen = require("pptxgenjs");

const INK="111418", MID="4A5560", DIM="7B8794", LINE="DFE4E9",
      ACC="1B4DD8", WARN="8A5300", GOOD="0D6B3F",
      DARK="111823", DARKMID="9FB0C4", TINT="F2F6FF";
const SANS="Calibri", MONO="Courier New";
const W=13.3, H=7.5, M=0.62;                       // LAYOUT_WIDE
const CW = W - M*2;                                // content width 12.06

const p = new pptxgen();
p.layout = "LAYOUT_WIDE";                          // BEFORE any slide
p.author = "Eldrion"; p.title = "Eldrion — iTNT Hub";

let n = 0;
function slide(dark){
  n++;
  const s = p.addSlide();
  if (dark) s.background = { color: DARK };
  s.addText(String(n).padStart(2,"0"), { x:W-M-0.6, y:H-0.52, w:0.6, h:0.3,
    align:"right", fontSize:9, color: dark?DARKMID:DIM, fontFace:MONO, margin:0 });
  return s;
}
function kicker(s, t, dark){
  s.addText(t.toUpperCase(), { x:M, y:0.5, w:CW, h:0.3, fontSize:10, bold:true,
    charSpacing:1.6, color: dark?"7FA3F0":ACC, fontFace:SANS, margin:0 });
}
function title(s, t, dark, y, size){
  s.addText(t, { x:M, y:y||0.92, w:CW, h:size>=30?1.5:1.0, fontSize:size||27, bold:true,
    color: dark?"FFFFFF":INK, fontFace:SANS, margin:0, lineSpacing:(size||27)*1.14 });
}
function body(s, t, o){
  s.addText(t, Object.assign({ fontSize:12.5, color:MID, fontFace:SANS, margin:0,
    lineSpacing:19, valign:"top" }, o));
}
function bullets(s, items, o){
  const runs = items.map((tx,i)=>({ text:tx, options:{ bullet:true,
    breakLine: i < items.length-1, paraSpaceAfter:7 } }));
  s.addText(runs, Object.assign({ fontSize:11.5, color:MID, fontFace:SANS,
    margin:0, lineSpacing:17, valign:"top" }, o));
}
function foot(s, t, dark){
  s.addText(t, { x:M, y:H-0.86, w:CW-0.8, h:0.55, fontSize:8.5,
    color: dark?DARKMID:DIM, fontFace:MONO, margin:0, lineSpacing:12, valign:"top" });
}
function card(s, x, y, w, h, fill){
  s.addShape(p.ShapeType.rect, { x, y, w, h, fill:{ color: fill||"F7F9FB" },
    line:{ color:LINE, width:0.75 } });
}

/* 1 ─ title (dark) */
{
  const s = slide(true);
  kicker(s,"Eldrion · Chennai, Tamil Nadu",true);
  title(s,"Your company's rules,\ncompiled for AI agents.",true,0.95,40);
  body(s,"We compile a team's scattered engineering knowledge — code, pull-request threads, design docs, decisions — into evidence-cited claims, and those claims into certified skills that AI coding agents execute.",
    { x:M, y:3.15, w:8.6, h:1.0, fontSize:14, color:"D6E0EC" });
  body(s,"Every claim is a verbatim quote from a real source line. Every certified skill carries the name of the human who approved it. If it cannot be quoted, it does not ship — enforced as a build gate, not a guideline.",
    { x:M, y:4.25, w:8.6, h:1.0, fontSize:14, color:"D6E0EC" });
  foot(s,"Two co-founders · pre-revenue · bootstrapped · incorporation in progress\nApplying to iTNT PATHFINDER. Every figure in this deck is traceable to a file or test in our repository; the source is printed beside it.",true);
}

/* 2 ─ problem */
{
  const s = slide();
  kicker(s,"The problem");
  title(s,"AI agents now have write access to production code.\nThey are guessing at your team's conventions.");
  body(s,"A team's real rules — why this database, why never that pattern, what the migration convention is — live in PR threads, design docs, and the heads of people who left.",
    { x:M, y:2.75, w:5.7, h:1.0 });
  body(s,"An agent writing code for your team needs your team's rules, not the internet's average of them. Today it either lacks them, or it “remembers” them probabilistically with no way to prove where a rule came from or who stands behind it.",
    { x:M, y:3.85, w:5.7, h:1.3 });
  body(s,"When the guess is wrong, the cost lands downstream: the wrong migration, the reverted pull request, the 3am page.",
    { x:M, y:5.25, w:5.7, h:0.8 });

  card(s, 6.9, 2.75, 5.78, 1.85, TINT);
  body(s,"The gap nobody fills: every AI coding tool today is single-player. Its context is your context. Nobody ships the multiplayer act — a rule your teammate approved, steering your agent.",
    { x:7.2, y:3.0, w:5.2, h:1.4, fontSize:13, color:INK, bold:false });
  body(s,"That is a governance problem before it is a retrieval problem. An organisation cannot hold an agent accountable to a convention it has no record of approving.",
    { x:6.9, y:4.85, w:5.78, h:1.0 });
}

/* 3 ─ what we built */
{
  const s = slide();
  kicker(s,"What we built — deployed, not designed");
  title(s,"A compiler with a certification gate.",null,0.92,27);
  const steps = [
    ["Extract","threads, docs, code\n→ claims",0],
    ["Verbatim gate","claim ⊂ source,\nor it fails closed",1],
    ["Judge","precision pass\nover raw claims",0],
    ["Distill","one skill per topic,\nevery step cited",0],
    ["Certify","a named human\napproves",1],
    ["Seal","hash-bound\nartifact",0],
    ["Serve","over MCP\ninto the agent",0]];
  const sw = CW/7;
  steps.forEach(([t,d,gate],i)=>{
    const x = M + i*sw;
    s.addShape(p.ShapeType.rect,{ x, y:2.15, w:sw, h:1.25,
      fill:{ color: gate?TINT:"FFFFFF" }, line:{ color: gate?"C5D4F7":LINE, width:0.75 } });
    s.addText(t,{ x, y:2.28, w:sw, h:0.3, align:"center", fontSize:11.5, bold:true,
      color:INK, fontFace:SANS, margin:0 });
    s.addText(d,{ x, y:2.62, w:sw, h:0.7, align:"center", fontSize:8.5,
      color:DIM, fontFace:SANS, margin:0, lineSpacing:11 });
  });
  body(s,"The invariant that decides everything: a claim's assertion must be a verbatim substring of the evidence it cites. Checked mechanically on every build, fail-closed, and independent of which model produced it.",
    { x:M, y:3.75, w:5.7, h:1.2 });
  body(s,"Sealing binds what is served to what was approved: served ⇔ certified ⇔ hashed. A skill edited in place after the build is never served.",
    { x:M, y:5.05, w:5.7, h:0.9 });
  body(s,"Compilation runs on the customer's own machine and is deterministic — zero model calls on customer data, the raw repository never reaches us. Only the sealed artifact is pushed, and our cloud runs no inference: it verifies a hash and serves.",
    { x:6.9, y:3.75, w:5.78, h:1.4 });
  body(s,"That is the privacy story and the reproducibility story in one mechanism.",
    { x:6.9, y:5.25, w:5.78, h:0.6 });
  foot(s,"src/praxis/compiler · src/praxis/brain/{merkle,attestation,governance}.py · tests/test_conversation_faithfulness.py");
}

/* 4 ─ evidence grid */
{
  const s = slide();
  kicker(s,"Evidence — measured on messy public data, not on a demo");
  title(s,"What is actually built and running.",null,0.92,27);
  const stats = [
    ["992 → 342", INK, "turns from 40 astral-sh/ruff threads → evidence-cited claims across 38 topics, each with a permalink to the exact comment"],
    ["1.000 / 0.778", GOOD, "judge-tier precision / recall on a 24-span hand-labelled holdout"],
    ["38 / 38", GOOD, "faithfulness suite, with the real-data invariant running, not skipped"],
    ["597 + 1,217", INK, "tests passing — compiler and client repositories, both re-run 2026-08-02"],
    ["25", INK, "architecture decision records govern the frozen invariants; a commit hook blocks any commit while the gate is red"],
    ["403", INK, "hosted gateway live on Cloud Run with per-user GitHub auth; cross-tenant access returns 403, IDOR-tested"],
    ["5", INK, "agent surfaces wired by one command — Claude Code, Claude Desktop, Cursor, Codex, Antigravity"],
    ["46 / 46", INK, "defects from a 69-agent adversarial self-audit — all closed, each re-verified, list published in-repo"]];
  const cw2 = CW/4, rowY = [2.1, 4.15];
  stats.forEach((st,i)=>{
    const x = M + (i%4)*cw2, y = rowY[Math.floor(i/4)];
    s.addText(st[0],{ x, y, w:cw2-0.25, h:0.55, fontSize:st[0].length>9?21:26, bold:true,
      color:st[1], fontFace:SANS, margin:0 });
    s.addText(st[2],{ x, y:y+0.62, w:cw2-0.25, h:1.25, fontSize:9.5, color:MID,
      fontFace:SANS, margin:0, lineSpacing:13, valign:"top" });
  });
  foot(s,"A real agent session queried the DEPLOYED endpoint over MCP and returned live governance state from a sealed brain\n— 1,006 claims, score 100, grade A, 0 violations. Not localhost: the deployed URL, a real client, a real bearer identity.");
}

/* 5 ─ technical contribution */
{
  const s = slide();
  kicker(s,"The technical contribution");
  title(s,"Three mechanisms that interlock — and why it is not a program per se.",null,0.92,25);
  const mech = [
    ["1 · Containment gate","Extraction is constrained so an output assertion must occur verbatim inside its cited evidence. The system fails closed rather than emitting an unsupported claim."],
    ["2 · Hash binding","Approved artifacts are sealed into a Merkle-committed structure; every served claim carries an inclusion proof a third party can check with a script that never imports our code."],
    ["3 · Recompute on load","The seal is re-verified at serving time, so tampering between build and serve is detected rather than trusted away."]];
  const cw3 = CW/3;
  mech.forEach(([h,d],i)=>{
    const x = M + i*cw3;
    card(s, x, 2.2, cw3-0.3, 1.95);
    s.addText(h,{ x:x+0.25, y:2.42, w:cw3-0.8, h:0.3, fontSize:13, bold:true,
      color:INK, fontFace:SANS, margin:0 });
    s.addText(d,{ x:x+0.25, y:2.78, w:cw3-0.8, h:1.25, fontSize:10.5, color:MID,
      fontFace:SANS, margin:0, lineSpacing:14, valign:"top" });
  });
  card(s, M, 4.4, CW, 1.05, TINT);
  s.addText([{ text:"Section 3(k) posture. ", options:{ bold:true, color:INK }},
             { text:"The claim we intend is drawn to the interlock — a fail-closed provenance chain producing a tamper-evident, independently verifiable artifact — as a technical effect on the reliability of a computer system, rather than to an algorithm or a business method in isolation.", options:{ color:MID }}],
    { x:M+0.3, y:4.58, w:CW-0.6, h:0.75, fontSize:11.5, fontFace:SANS, margin:0, lineSpacing:16 });
  s.addText([{ text:"DRAFTED, NOT FILED   ", options:{ bold:true, color:WARN, fontFace:MONO, fontSize:9 }},
             { text:"A patent-attorney-ready technical disclosure exists, with every technical claim traceable to a file or test and mechanically enforced by a test suite. No application has been filed and no right is granted or pending. Filing is a founder-and-attorney action.", options:{ color:MID, fontSize:10.5 }}],
    { x:M, y:5.65, w:CW, h:0.7, fontFace:SANS, margin:0, lineSpacing:14 });
}

/* 6 ─ open research question */
{
  const s = slide();
  kicker(s,"The open research question — this is the deep-tech section");
  title(s,"Extraction generalisation is the weak link,\nand we measured it rather than assuming it.",null,0.9,25);
  s.addTable([
    [{ text:"CORPUS", options:{ bold:true, fontSize:9, color:DIM, charSpacing:1 }},
     { text:"EXTRACTION PRECISION", options:{ bold:true, fontSize:9, color:DIM, charSpacing:1, align:"right" }}],
    [{ text:"astral-sh/ruff  (tuned on)", options:{ color:INK }},
     { text:"0.750", options:{ bold:true, color:INK, align:"right" }}],
    [{ text:"pallets/flask  (held out)", options:{ color:INK }},
     { text:"0.058", options:{ bold:true, color:WARN, align:"right" }}],
    [{ text:"expressjs/express  (held out)", options:{ color:INK }},
     { text:"0.0", options:{ bold:true, color:WARN, align:"right" }}]],
    { x:M, y:2.55, w:5.7, colW:[3.7,2.0], fontSize:11.5, fontFace:SANS,
      border:{ type:"solid", color:LINE, pt:0.75 }, rowH:0.34, valign:"middle" });
  body(s,"Hand-labelled: 2 real conventions among 34 kept spans on flask. The weak-supervision label model built specifically to close this gap did not close it. The ceiling is a measured property of lexical methods on corpora with a low base rate of stated conventions — not a tuning failure.",
    { x:M, y:4.35, w:5.7, h:1.5 });
  body(s,"The boundary has two dimensions, and we were wrong about it before we measured. We first wrote that the precondition was how a team writes, and that the medium was immaterial. It is both.",
    { x:6.9, y:2.55, w:5.78, h:1.1 });
  body(s,"A thread comment says “we should X because Y” in one breath. A design document splits the rule under Decision from the reason under Context — which is what makes it a good document. Our own decision-record corpus, the most on-target prose we have, scores lowest of everything measured on a shape detector built for threads: 0.0119. Confirmed externally 2026-08-03: kubernetes/community measures precision 0.525 — second best of four — on density 0.0164, second worst.",
    { x:6.9, y:3.7, w:5.78, h:1.6 });
  card(s, 6.9, 5.35, 5.78, 1.1, "FDF6EC");
  s.addText([{ text:"Proven: ", options:{ bold:true, color:INK }},
             { text:"the ceiling exists, and it is register-and-medium dependent. ", options:{ color:MID }},
             { text:"Hypothesised: ", options:{ bold:true, color:INK }},
             { text:"that a learned span-selection ranker clears it. That experiment is designed and not yet run — genuinely TRL 1–3, and it is what we want incubation time for.", options:{ color:MID }}],
    { x:7.15, y:5.5, w:5.3, h:0.85, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
}

/* 7 ─ probes */
{
  const s = slide();
  kicker(s,"How we do research — the part most decks leave out");
  title(s,"Four bounded probes, pre-registered gates.\nThree failed. We kept all four in the record.",null,0.9,25);
  const hdr = t => ({ text:t, options:{ bold:true, fontSize:9, color:DIM, charSpacing:1 }});
  s.addTable([
    [hdr("PROBE"), hdr("MEASURED"), hdr("VERDICT")],
    [{ text:"Policy filter over served claims", options:{ bold:true, color:INK }},
     { text:"precision 0.786 / recall 0.733 on 30 labelled payloads; on 190,505 real served claims it caught zero credential or private-content leaks", options:{ color:MID }},
     { text:"FAILED — three miss classes are unreachable by any pattern rule. Ships wired into nothing.", options:{ color:WARN }}],
    [{ text:"Structural (AST) convention rule", options:{ bold:true, color:INK }},
     { text:"in-sample 1.000 / 1.000; held-out on a repository never tuned against, precision 0.700 against a 1.000 bar", options:{ color:MID }},
     { text:"FAILED — no threshold clears both splits; pinned by a test so the result is revisited if that changes.", options:{ color:WARN }}],
    [{ text:"Zero-knowledge proof of the verbatim invariant", options:{ bold:true, color:INK }},
     { text:"works: a verifier holding no evidence accepts a real receipt and rejects a journal-and-claims rewrite. Cost: 566 s and 1.11 MB of receipt for 100 claims", options:{ color:MID }},
     { text:"KILLED — ≈12 CPU-days and ≈2 TB per real brain. Its own kill criterion fired.", options:{ color:WARN }}],
    [{ text:"Hardware-bound certification signing", options:{ bold:true, color:INK }},
     { text:"implemented; the physical-key touch clause is unverified — no security key on the build machine", options:{ color:MID }},
     { text:"OPEN", options:{ color:MID }}]],
    { x:M, y:2.5, w:CW, colW:[2.9,5.5,3.66], fontSize:10, fontFace:SANS,
      border:{ type:"solid", color:LINE, pt:0.75 }, valign:"top", autoPage:false });
  foot(s,"Each probe was given its gate BEFORE it ran, and none was loosened when the result was wanted. We are showing you three failures on purpose:\na research claim is only worth what its discipline is worth, and unresolved technical uncertainty is the thing this programme exists to fund.");
}

/* 8 ─ market & model */
{
  const s = slide();
  kicker(s,"Who it is for, and how it makes money");
  title(s,"Sold to the people accountable for conventions\nthey cannot enforce.",null,0.9,25);
  body(s,"ICP: a 50–500 person engineering organisation, sold to tech leads and architects. One precondition we state up front rather than discover during onboarding: the team's governance knowledge has to already be written as structured normative prose — decision records, RFCs, contributing guides, or well-run issue threads.",
    { x:M, y:2.6, w:5.7, h:1.6 });
  body(s,"Model: per-seat B2B, free for individual developers, with hosted serving as the margin. Compilation is client-side; we host and serve the sealed artifact.",
    { x:M, y:4.3, w:5.7, h:0.9 });
  body(s,"Why it compounds: every certification by anyone on the team upgrades everyone's agent, so value grows with team size rather than with usage.",
    { x:M, y:5.3, w:5.7, h:0.9 });
  card(s, 6.9, 2.6, 5.78, 1.15, "FDF6EC");
  s.addText([{ text:"Market sizing is the one slide here not traceable to our repository. ", options:{ bold:true, color:INK }},
             { text:"We have not commissioned or validated a market study, and we would rather show the arithmetic than quote a headline number we cannot defend.", options:{ color:MID }}],
    { x:7.15, y:2.78, w:5.3, h:0.9, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
  s.addTable([
    [{ text:"Bottom-up logic", options:{ bold:true, color:INK }},
     { text:"(Indian engineering orgs in the 50–500 band) × (share whose governance prose meets the precondition) × (seats reached) × (per-seat price)", options:{ color:MID }}],
    [{ text:"Inputs needed", options:{ bold:true, color:INK }},
     { text:"[to be sourced] — org counts and the precondition share are both unvalidated; price point is not yet tested against a paying customer", options:{ color:MID }}]],
    { x:6.9, y:3.95, w:5.78, colW:[1.75,4.03], fontSize:10, fontFace:SANS,
      border:{ type:"solid", color:LINE, pt:0.75 }, valign:"top" });
  body(s,"Honest position: we can defend the mechanism and the measurements. We cannot yet defend a market number, and we are not going to invent one.",
    { x:6.9, y:5.65, w:5.78, h:0.8, color:INK });
}

/* 9 ─ team */
{
  const s = slide();
  kicker(s,"Team");
  title(s,"Two co-founders, both with peer-reviewed research output.",null,0.92,26);
  body(s,"Prabhakaran S. — technical co-founder, full-time. B.Tech CSE with an AI/ML specialisation. Three months full-time since May 2026. Every line of production code to date is his own.",
    { x:M, y:2.25, w:5.7, h:1.1 });
  s.addText([{ text:"Building Tracking Resilience in ADAS: A Memory-Based Approach using LC-YOLO and Temporal Buffers", options:{ italic:true, color:INK }},
             { text:" — accepted for publication, SCITEPRESS, camera-ready submitted.", options:{ color:MID }},
             { text:"\ncomputer vision / ADAS", options:{ color:DIM, fontFace:MONO, fontSize:8.5 }}],
    { x:M, y:3.45, w:5.7, h:1.2, fontSize:11, fontFace:SANS, margin:0, lineSpacing:15, valign:"top" });
  body(s,"Athithya S A — Chief Business Officer, co-founder, part-time. Final-year student, SRM Institute of Science & Technology, Chennai. Owns the go-to-market side.",
    { x:6.9, y:2.25, w:5.78, h:1.1 });
  s.addText([{ text:"Real-Time Detection of DDoS Detection and Mitigation by Hybrid Particle Swarm Optimization with CNN and LSTM", options:{ italic:true, color:INK }},
             { text:" — IEEE, ICCECE 2026, 6 February 2026; third of six authors.", options:{ color:MID }},
             { text:"\nDOI 10.1109/ICCECE69715.2026.11492794 · network-security ML", options:{ color:DIM, fontFace:MONO, fontSize:8.5 }}],
    { x:6.9, y:3.45, w:5.78, h:1.2, fontSize:11, fontFace:SANS, margin:0, lineSpacing:15, valign:"top" });
  card(s, M, 4.75, CW, 0.75, "FDF6EC");
  s.addText([{ text:"Both papers are in other domains ", options:{ bold:true, color:INK }},
             { text:"— included as evidence of research-execution capability, not as evidence for Eldrion's technology. Titles are quoted exactly as published.", options:{ color:MID }}],
    { x:M+0.3, y:4.92, w:CW-0.6, h:0.5, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
  body(s,"Status, plainly: one co-founder is part-time and finishing his degree, so the go-to-market gap is now owned, not closed — a named part-time co-founder is not proven distribution. The company is not yet incorporated (Chennai registration in progress). There is no DPIIT recognition, no filed patent, and zero paying customers and zero confirmed users. Everything on slide 4 is built; none of it is sold.",
    { x:M, y:5.65, w:CW, h:1.0, fontSize:11 });
}

/* 10 ─ the ask (dark) */
{
  const s = slide(true);
  kicker(s,"The ask",true);
  title(s,"A PATHFINDER seat — and the research time\nto answer slide 6.",true,0.92,28);
  body(s,"What we are asking iTNT for: a place in PATHFINDER incubation. We meet its published bar today — TRL 3 and above, with a working prototype past MVP.",
    { x:M, y:2.7, w:6.6, h:0.9, color:"D6E0EC" });
  bullets(s,[
    "Run the span-selection ranker experiment — expand labels beyond the three corpora we hold, train, and benchmark leave-one-repository-out. This is the TRL 1–3 work that turns slide 6 from a measured problem into a measured result.",
    "Extend the document measurement past one corpus. As of 2026-08-03 we hold exactly one document-medium figure (0.525, kubernetes/community). One corpus is a data point; three would be a claim.",
    "Clearances and legal help — incorporation, DPIIT recognition and the provisional filing are all pending and all on the critical path.",
    "First real users. The product is built and unsold; that is the gap incubation is actually for."],
    { x:M, y:3.7, w:6.6, h:2.5, color:"BFCDDD", fontSize:11 });
  s.addTable([
    [{ text:"Working prototype / MVP", options:{ color:"FFFFFF" }}, { text:"MET — deployed and tested", options:{ color:"7FD8A6" }}],
    [{ text:"TRL 3+", options:{ color:"FFFFFF" }}, { text:"MET", options:{ color:"7FD8A6" }}],
    [{ text:"Incorporation", options:{ color:"FFFFFF" }}, { text:"IN PROGRESS — Chennai", options:{ color:"E8B87C" }}],
    [{ text:"DPIIT recognition", options:{ color:"FFFFFF" }}, { text:"NOT GRANTED — drafted", options:{ color:"E8B87C" }}],
    [{ text:"Provisional patent", options:{ color:"FFFFFF" }}, { text:"NOT FILED — drafted", options:{ color:"E8B87C" }}],
    [{ text:"Revenue / users", options:{ color:"FFFFFF" }}, { text:"ZERO", options:{ color:"E8B87C" }}]],
    { x:8.0, y:2.7, w:4.68, colW:[2.5,2.18], fontSize:10.5, fontFace:SANS,
      border:{ type:"solid", color:"2C3A4E", pt:0.75 }, rowH:0.36, valign:"middle" });
  body(s,"Funding ask: to be set by the founders against the programme's own instrument — we would rather name a number that matches what iTNT offers at this stage than anchor on a round figure.",
    { x:8.0, y:5.15, w:4.68, h:1.1, color:"BFCDDD", fontSize:10.5 });
}

/* 11 ─ appendix */
{
  const s = slide();
  kicker(s,"Appendix · what is not done");
  title(s,"The list we keep so a reviewer does not have to find it.",null,0.92,25);
  bullets(s,[
    "No user has been confirmed. The product was sent to one prospective design partner on 2026-07-28; installation and usage were never verified. The honest external-user count is zero.",
    "Extraction does not generalise yet — slide 6. The ranker that might fix it is designed, not run.",
    "Three of four research probes failed their own gates — slide 7 — and each ships wired into nothing. There is no policy gateway and no zero-knowledge-verified compilation in the product."],
    { x:M, y:2.4, w:5.7, h:3.2 });
  bullets(s,[
    "The document medium rests on exactly one corpus: 0.525 on kubernetes/community, measured 2026-08-03 and held out. The three thread figures are still the bulk of what we know.",
    "Two connectors are implemented and tested against documented payload shapes but never exercised against a live workspace (Confluence, Jira, Slack fetch).",
    "Certification identity is local today: the approval chain proves self-consistency, not authorship, until hardware key signing binds it."],
    { x:6.9, y:2.4, w:5.78, h:3.0 });
  card(s, 6.9, 5.55, 5.78, 0.85, TINT);
  s.addText([{ text:"Why this slide exists: ", options:{ bold:true, color:INK }},
             { text:"the whole product is an argument that claims should carry their evidence. A deck that did not hold itself to that would be arguing against its own thesis.", options:{ color:MID }}],
    { x:7.15, y:5.72, w:5.3, h:0.6, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
}

p.writeFile({ fileName: process.argv[2] || "pitch_deck.pptx" })
 .then(f => console.log("wrote", f, "-", n, "slides"));
