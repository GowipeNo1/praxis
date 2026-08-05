// Generates docs/itnt/pitch_deck.pptx — the same 11 slides as docs/itnt/pitch_deck.html.
// Edit BOTH when a figure changes; the .html is the readable source, this is the editable
// deliverable. Every number here is traceable to a file or test in this repo.
//
// KNOWN DIVERGENCE: the .html carries two SVG diagrams this file does not reproduce —
// the trust-boundary architecture diagram (slide 4) and the density-vs-precision scatter
// (slide 6). Print the HTML to PDF for the version with them; this .pptx is for editing.
//
//   npm install pptxgenjs
//   node tools/build_pitch_deck.js docs/itnt/pitch_deck.pptx
//
// If pptxgenjs sits in another directory's node_modules, point NODE_PATH at it:
//   NODE_PATH=<dir>/node_modules node tools/build_pitch_deck.js <out.pptx>

const pptxgen = require("pptxgenjs");

// Palette — mirrors the :root block in docs/itnt/pitch_deck.html. The emblem is
// neutral, so the deck is achromatic apart from TWO signal hues:
//   teal 0E5C68 = measured / verified / ours     rust 9A4A1C = unproven / failed
// GOOD is deliberately the same teal as ACC: two states, not a stoplight.
const INK="14171B", MID="4B5560", DIM="646E79", LINE="E3E1DC",
      ACC="0E5C68", ACCS="EAF3F4", ACCL="BCD9DD",
      WARN="9A4A1C", WARNS="FBF2EC", WARNL="ECD5C2",
      GOOD="0E5C68", GOODS="EAF3F4", GOODL="BCD9DD",
      DARK="0B1417", DMID="B7C6CA", DDIM="6E8288", PAPER="F5F3EF";
// Brand faces. Verified installed on the build machine (System.Drawing enumeration):
// "Test Söhne Breit Halbfett", "Test Söhne Breit Kräftig", "Eldrion". PowerPoint on a
// machine without them substitutes — the PDF exported from pitch_deck.html is the safe
// distribution format. Body text stays Calibri: the Söhne Breit trial faces are subset to
// 68 codepoints (letters, digits, . , -) and would fall back mid-sentence on any colon,
// bracket or dash.
const SANS="Calibri", MONO="Courier New";
const DISP="Test Söhne Breit Halbfett", WORD="Eldrion";
const EMBLEM="F:/Documents/Eldrion/Design/SVG/Emblem.svg".replace(/svg$/, "svg");
const EMBLEM_PNG="F:/Documents/Eldrion/Design/Emblem.png";
const fs=require("fs");
const hasEmblem=fs.existsSync(EMBLEM_PNG);
function emblem(s, dark){
  if(!hasEmblem) return;
  if(dark) s.addImage({ path:EMBLEM_PNG, x:W-1.45, y:0.42, w:0.85, h:0.62 });
}
const W=13.3, H=7.5, M=0.62, CW=W-M*2;

const p = new pptxgen();
p.layout = "LAYOUT_WIDE";
p.author = "Eldrion"; p.title = "Eldrion — iTNT Hub";

let n = 0;
function slide(dark){
  n++;
  const s = p.addSlide();
  s.background = { color: dark ? DARK : "FCFBF9" };
  // corner tab — mirrors .slide::before in the HTML (36mm of 338mm wide, 1.5mm tall)
  s.addShape(p.ShapeType.rect, { x:0, y:0, w:1.42, h:0.06,
    fill:{ color: dark?"2F7F8B":ACC }, line:{ type:'none' } });
  s.addText(String(n).padStart(2,"0"), { x:W-M-0.6, y:H-0.5, w:0.6, h:0.3, align:"right",
    fontSize:9, color: dark?"6A848E":DIM, fontFace:MONO, margin:0 });
  return s;
}
// kicker carries a short leading rule, as it does in the HTML
function kicker(s,t,d){
  s.addShape(p.ShapeType.rect, { x:M, y:0.585, w:0.28, h:0.015,
    fill:{ color: d?"6FBFC9":ACC }, line:{ type:'none' } });
  s.addText(t.toUpperCase(), { x:M+0.4, y:0.45, w:CW-0.4, h:0.3, fontSize:10,
    bold:true, charSpacing:1.7, color: d?"6FBFC9":ACC, fontFace:SANS, margin:0 });
}
const title = (s,t,d,y,sz) => s.addText(t, { x:M, y:y||0.88, w:CW, h:(sz||26)>=34?1.7:1.15,
  fontSize:sz||26, bold:true, color: d?"FFFFFF":INK, fontFace:DISP, margin:0,
  lineSpacing:(sz||26)*1.12 });
const body = (s,t,o) => s.addText(t, Object.assign({ fontSize:12, color:MID, fontFace:SANS,
  margin:0, lineSpacing:18, valign:"top" }, o));
function bullets(s, items, o){
  s.addText(items.map((tx,i)=>({ text:tx, options:{ bullet:true,
    breakLine: i<items.length-1, paraSpaceAfter:7 } })),
    Object.assign({ fontSize:11, color:MID, fontFace:SANS, margin:0, lineSpacing:16,
      valign:"top" }, o));
}
const foot = (s,t,d) => s.addText(t, { x:M, y:H-0.84, w:CW-0.75, h:0.55, fontSize:8.5,
  color: d?DDIM:DIM, fontFace:MONO, margin:0, lineSpacing:12, valign:"top" });
// tinted ground + hairline in the variant hue. A thick coloured left rule is the
// stock callout tell and says nothing the tint is not already saying.
// Teal and rust sit at a 1.23:1 luminance ratio — identical in a photocopy, and
// panels photocopy. The unproven state carries a dashed rule so the semantic
// survives monochrome without relying on hue.
const card = (s,x,y,w,h,fill,line) => s.addShape(p.ShapeType.rect, { x, y, w, h,
  fill:{ color: fill||PAPER },
  line: fill===WARNS ? { color: line||LINE, width:0.75, dashType:"dash" }
                     : { color: line||LINE, width:0.75 } });

/* 1 ─ title */
{
  const s = slide(true);
  emblem(s,true);
  kicker(s,"Eldrion · Chennai, Tamil Nadu",true);
  title(s,"Your AI agents are writing production code.\nProve they followed the rules.",true,0.88,36);
  body(s,"Engineering teams have approved standards. Their AI coding agents ignore them, and nobody can show otherwise afterwards.",
    { x:M, y:3.35, w:9.4, h:0.7, fontSize:14, color:"E2E9F0" });
  s.addText([{ text:"Eldrion is a company brain — one your agents obey, not one your people query. ",
               options:{ bold:true, color:"FFFFFF" }},
             { text:"It compiles a team's approved rules into certified skills that agents execute: every rule a verbatim quote from its source, every approval carrying a named human, the whole artifact sealed so tampering is detectable.",
               options:{ color:"E2E9F0" }}],
    { x:M, y:4.2, w:9.4, h:1.2, fontSize:14, fontFace:SANS, margin:0, lineSpacing:19 });
  foot(s,"Two co-founders · pre-revenue · bootstrapped · incorporation in progress · eldrion.in\nApplying to iTNT PATHFINDER. Every figure in this deck is measured in our own repository; its source is printed beside it. Compiled 2026-08-05.",true);
}

/* 2 ─ problem */
{
  const s = slide();
  kicker(s,"The problem");
  title(s,"Agents got write access before anyone\nworked out how to govern them.");
  body(s,"A team's real standards — the migration convention, the banned pattern, the reason this database and not that one — exist. They are written in ADRs, contributing guides and design docs.",
    { x:M, y:2.7, w:5.6, h:1.1 });
  body(s,"The agent does not follow them. It follows the internet's average, because that is what it was trained on. When the guess is wrong the cost lands downstream: the wrong migration, the reverted PR, the 3am page.",
    { x:M, y:3.9, w:5.6, h:1.5 });
  body(s,"And when someone asks “was this change compliant with our standard?” — there is no answer that isn't somebody's recollection.",
    { x:M, y:5.5, w:5.6, h:0.9 });
  // Evidence note. Sits in the left column only — foot() spans the full content width and
  // would run under the overhang card on the right, which ends at y=6.88.
  s.addText("Observed 2026-08-05 — Plane (plane.so) sells agents that “read across every project, cycle, doc, and thread” to Sony, Accenture and Amazon, with no citation or approval step in the product.",
    { x:M, y:6.42, w:6.1, h:0.46, fontSize:8, color:DIM, fontFace:MONO, margin:0,
      lineSpacing:11, valign:"top" });
  card(s, 6.85, 2.7, 5.83, 2.0, ACCS, ACCL);
  s.addText([{ text:"Two questions no tool answers today:\n", options:{ bold:true, color:INK }},
             { text:"1. ", options:{ bold:true, color:INK }},
             { text:"Can you make every engineer's agent obey a rule your architect approved?\n", options:{ color:MID }},
             { text:"2. ", options:{ bold:true, color:INK }},
             { text:"Can you prove afterwards that it did, to someone who does not trust you?", options:{ color:MID }}],
    { x:7.15, y:2.95, w:5.25, h:1.6, fontSize:11.5, fontFace:SANS, margin:0, lineSpacing:16 });
  body(s,"Every AI coding tool today is single-player — its context is your context. Nobody ships the multiplayer act: a rule your teammate approved, steering your agent.",
    { x:6.85, y:4.95, w:5.83, h:0.75 });
  body(s,"That is a governance problem before it is a retrieval problem.",
    { x:6.85, y:5.75, w:5.83, h:0.35 });
  // card bottom must clear y=7.0: the slide number occupies 12.08-12.68 x 7.0-7.3,
  // and this card runs to x=12.68, so a taller card puts the number on its corner.
  card(s, 6.85, 6.10, 5.83, 0.78, PAPER, LINE);
  s.addText([{ text:"The overhang: ", options:{ bold:true, color:INK }},
             { text:"models crossed the line into writing production code autonomously in the last eighteen months. Nothing crossed the line into governing what they may assert. Our bet, stated plainly: in five years no agent ships production code ungoverned.", options:{ color:MID }}],
    { x:7.1, y:6.24, w:5.33, h:0.6, fontSize:9.5, fontFace:SANS, margin:0, lineSpacing:12 });
}

/* 3 ─ the measured insight */
{
  const s = slide();
  kicker(s,"What we measured, and what it forced us to change");
  title(s,"Most people here think this is a retrieval problem.\nWe measured that it is not.",null,0.88,24);
  const bars = [["astral-sh/ruff   threads, tuned on",0.750,GOOD],
                ["kubernetes/community   documents, held out",0.525,GOOD],
                ["pallets/flask   threads, held out",0.058,WARN],
                ["expressjs/express   threads, held out",0.0,"D6D2CB"]];
  const bx=5.15, bw=5.6;
  bars.forEach(([nm,v,col],i)=>{
    const y = 2.45 + i*0.46;
    s.addText(nm,{ x:M, y, w:4.4, h:0.3, fontSize:10.5, color:INK, bold:true, fontFace:SANS, margin:0 });
    s.addShape(p.ShapeType.rect,{ x:bx, y:y+0.03, w:bw, h:0.26, fill:{color:"EFECE7"}, line:{color:"EFECE7",width:0} });
    if (v>0) s.addShape(p.ShapeType.rect,{ x:bx, y:y+0.03, w:Math.max(bw*v,0.05), h:0.26, fill:{color:col}, line:{color:col,width:0} });
    s.addText(v.toFixed(3),{ x:bx+bw+0.15, y, w:0.9, h:0.3, fontSize:12, bold:true,
      color: v>=0.5?GOOD:WARN, fontFace:DISP, margin:0 });
  });
  body(s,"Extraction precision, same extractor, same labelling rubric. 0.750 tuned and 0.525 held out on corpora whose teams write conventions down; 0.058 and 0.0 on corpora whose teams argue them out in threads. We built the retrieval product first and then measured it, which is how we found out. The split is not random: the top two are teams that write their conventions down as structured prose. The bottom two argue them out in casual discussion.",
    { x:M, y:4.45, w:5.6, h:1.2 });
  card(s, 6.85, 4.4, 5.83, 1.3, WARNS, WARNL);
  s.addText([{ text:"The uncomfortable consequence we did not dodge: ", options:{ bold:true, color:INK }},
             { text:"a team disciplined enough to keep good ADRs is the team that LEAST feels the pain of lost knowledge. So “we find your team's knowledge” sells a painkiller to people who are not in pain.", options:{ color:MID }}],
    { x:7.15, y:4.6, w:5.25, h:1.0, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
  card(s, M, 5.85, CW, 0.95, ACCS, ACCL);
  s.addText([{ text:"So we stopped selling extraction and started selling enforcement. ", options:{ bold:true, color:INK }},
             { text:"For a team that has already written its rules down, the unsolved problem is not finding them — it is making agents obey them and proving it. Nobody builds a Merkle-sealed certification chain to solve search.", options:{ color:MID }}],
    { x:M+0.28, y:6.02, w:CW-0.56, h:0.7, fontSize:11.5, fontFace:SANS, margin:0, lineSpacing:15 });
}

/* 4 ─ what we built */
{
  const s = slide();
  kicker(s,"What we built — deployed, not designed");
  title(s,"A company brain with a certification gate.",null,0.88,26);
  const steps=[["Extract","threads, docs, code\n→ claims",0],["Verbatim gate","claim ⊂ source,\nor it fails closed",1],
    ["Judge","precision pass\nover candidates",0],["Distill","one skill per topic,\nevery step cited",0],
    ["Certify","a named human\napproves",1],["Seal","Merkle-committed\nartifact",0],["Serve","over MCP\ninto the agent",0]];
  const sw=CW/7;
  steps.forEach(([t,d,g],i)=>{
    const x=M+i*sw;
    s.addShape(p.ShapeType.rect,{ x, y:2.05, w:sw, h:1.15, fill:{color:g?ACCS:"FFFFFF"},
      line:{color:g?ACCL:LINE,width:0.75} });
    s.addText(t,{ x, y:2.16, w:sw, h:0.28, align:"center", fontSize:10.5, bold:true, color:INK, fontFace:SANS, margin:0 });
    s.addText(d,{ x, y:2.46, w:sw, h:0.65, align:"center", fontSize:8, color:DIM, fontFace:SANS, margin:0, lineSpacing:10 });
  });
  const mech=[["1 · Containment","A claim's assertion must occur verbatim inside the evidence it cites. Checked on every build. Fail-closed — it refuses to emit an unsupported rule rather than guessing."],
    ["2 · Binding","Approved skills are sealed into a Merkle commitment. Every served claim carries an inclusion proof a third party can verify with a script that never imports our code."],
    ["3 · Recompute","The seal is re-verified at serving time, so tampering between build and serve is detected rather than trusted away."]];
  const cw3=CW/3;
  mech.forEach(([h,d],i)=>{
    const x=M+i*cw3;
    s.addText(h,{ x, y:3.45, w:cw3-0.35, h:0.28, fontSize:12.5, bold:true, color:INK, fontFace:SANS, margin:0 });
    s.addText(d,{ x, y:3.78, w:cw3-0.35, h:1.4, fontSize:10.5, color:MID, fontFace:SANS, margin:0, lineSpacing:14, valign:"top" });
  });
  s.addText([{ text:"The determinism is a constraint we chose, not a limitation we settled for. ", options:{ bold:true, color:INK }},
             { text:"Serving runs over MCP, which the engineer's agent already speaks — five surfaces today, none of which we build or maintain, and the seal is re-verified client-side, so the trust boundary survives the network. A governance record has to be reproducible by whoever audits it, and partner source cannot be sent to a third-party model. The repository never leaves the machine; what crosses is the sealed artifact — each rule a quoted sentence, its permalink, and its approver.", options:{ color:MID }}],
    { x:M, y:5.35, w:CW, h:0.9, fontSize:11.5, fontFace:SANS, margin:0, lineSpacing:16 });
  foot(s,"src/praxis/compiler · src/praxis/brain/{merkle,attestation,governance}.py · tests/test_conversation_faithfulness.py");
}

/* 5 ─ evidence */
{
  const s = slide();
  kicker(s,"Evidence — measured on messy public data, not on a demo");
  title(s,"What is actually running.",null,0.88,26);
  // Units sit UNDER their figure. Inline ("1.000 precision · 0.778 recall") overruns
  // the column at hero size and orphans the last unit onto its own line.
  const munit=(t,x,y)=>s.addText(t.toUpperCase(),{ x, y, w:2.3, h:0.22, fontSize:9.5,
    bold:true, charSpacing:1.4, color:DIM, fontFace:SANS, margin:0 });
  const fig=(t,x,col)=>s.addText(t,{ x, y:2.0, w:2.3, h:0.55, fontSize:34, bold:true,
    color:col||INK, fontFace:DISP, margin:0 });
  fig("38 of 38",M,GOOD); munit("faithfulness suite",M,2.56);
  s.addText([{ text:"Green, with the real-data invariant running, not skipped. ", options:{ bold:true, color:INK }},
             { text:"A commit hook blocks any commit while it is red. This is the gate the whole product rests on.", options:{ color:MID }}],
    { x:M, y:2.92, w:5.6, h:1.0, fontSize:11, fontFace:SANS, margin:0, lineSpacing:15 });
  fig("1.000",6.85); munit("precision",6.85,2.56);
  fig("0.778",9.2);  munit("recall",9.2,2.56);
  s.addText([{ text:"Judge tier on a 24-span hand-labelled holdout. ", options:{ bold:true, color:INK }},
             { text:"992 turns from 40 astral-sh/ruff threads → 342 evidence-cited claims across 38 topics, each with a permalink to the exact comment.", options:{ color:MID }}],
    { x:6.85, y:2.92, w:5.83, h:1.0, fontSize:11, fontFace:SANS, margin:0, lineSpacing:15 });
  const stats=[["610 and 1,217","tests passing — compiler and client repositories, both re-run 2026-08-05"],
    ["403","hosted gateway live on Cloud Run, per-user GitHub auth; cross-tenant access returns 403, IDOR-tested"],
    ["25","architecture decision records govern the frozen invariants"],
    ["46 of 46","defects from a 69-agent adversarial self-audit — all closed, list published in-repo"]];
  const cw4=CW/4;
  stats.forEach(([v,l],i)=>{
    const x=M+i*cw4;
    s.addText(v,{ x, y:4.25, w:cw4-0.3, h:0.5, fontSize:v.length>10?17:24, bold:true, color:INK, fontFace:DISP, margin:0 });
    s.addText(l,{ x, y:4.8, w:cw4-0.3, h:1.2, fontSize:9.5, color:MID, fontFace:SANS, margin:0, lineSpacing:12, valign:"top" });
  });
  foot(s,"A real agent session queried the DEPLOYED endpoint over MCP and returned live governance state from a sealed brain\n— 1,006 claims, score 100, grade A, 0 violations. Not localhost: the deployed URL, a real client, a real bearer identity.");
}

/* 6 ─ research question */
{
  const s = slide();
  kicker(s,"The open research question — the deep-tech core");
  title(s,"Extraction does not generalise yet.\nWe measured that rather than assuming it.",null,0.86,24);
  body(s,"Where conventions are argued out in casual threads, precision collapses to 0.058 — hand-labelled, 2 real conventions among 34 kept spans. The weak-supervision label model built to close that gap did not.",
    { x:M, y:2.55, w:5.6, h:1.3 });
  body(s,"The ceiling is a measured property of lexical methods on corpora with a low base rate of stated conventions — not a tuning failure.",
    { x:M, y:3.9, w:5.6, h:0.7 });
  card(s, M, 4.75, 5.6, 1.35, GOODS, GOODL);
  s.addText([{ text:"One structural fix already paid. ", options:{ bold:true, color:INK }},
             { text:"Rules hard-wrapped across two source lines were being emitted as subject-less fragments. Fixing the span boundary took document precision 0.358 → 0.525 with no regression on any thread corpus.", options:{ color:MID }}],
    { x:M+0.28, y:4.95, w:5.05, h:1.05, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
  body(s,"The boundary has two dimensions, and we were wrong before we measured. We first wrote that it depended only on how a team writes. It also depends on the medium: a thread says “we should X because Y” in one breath, while a document splits the rule under Decision from the reason under Context — which is what makes it a good document.",
    { x:6.85, y:2.55, w:5.83, h:1.7 });
  body(s,"Our own ADR corpus scores lowest of everything we have measured (0.0119) on a shape detector built for threads, while the external document corpus that scores second-highest on precision (0.525) scores second-lowest on density (0.0164).",
    { x:6.85, y:4.3, w:5.83, h:1.2 });
  card(s, 6.85, 5.6, 5.83, 1.15, WARNS, WARNL);
  s.addText([{ text:"Proven: ", options:{ bold:true, color:INK }},
             { text:"the ceiling exists and is register-and-medium dependent. ", options:{ color:MID }},
             { text:"Hypothesised: ", options:{ bold:true, color:INK }},
             { text:"a learned span-selection ranker clears it. Designed, not run — genuinely TRL 1–3, and what we want incubation time for.", options:{ color:MID }}],
    { x:7.13, y:5.78, w:5.28, h:0.9, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
}

/* 7 ─ probes */
{
  const s = slide();
  kicker(s,"How we do research — the part most decks leave out");
  title(s,"Four bounded probes, gates fixed in advance.\nThree failed. All four are in the record.",null,0.86,24);
  const hdr = t => ({ text:t, options:{ bold:true, fontSize:8.5, color:DIM, charSpacing:1 }});
  s.addTable([
    [hdr("PROBE"), hdr("MEASURED"), hdr("VERDICT")],
    [{ text:"Policy filter over served claims", options:{ bold:true, color:INK }},
     { text:"precision 0.786 / recall 0.733 on 30 labelled payloads; across 190,505 real served claims it caught ZERO credential or private-content leaks", options:{ color:MID }},
     { text:"FAILED — three miss classes are unreachable by any pattern rule. Ships wired into nothing.", options:{ color:WARN }}],
    [{ text:"Structural (AST) convention rule", options:{ bold:true, color:INK }},
     { text:"in-sample 1.000 / 1.000; held out on a repository never tuned against, precision 0.700 against a 1.000 bar", options:{ color:MID }},
     { text:"FAILED — no threshold clears both splits; pinned by a test so the negative result is revisited if that changes.", options:{ color:WARN }}],
    [{ text:"Zero-knowledge proof of the verbatim invariant", options:{ bold:true, color:INK }},
     { text:"works — a verifier holding no evidence accepts a real receipt and rejects a journal-and-claims rewrite. Cost: 566 s and 1.11 MB of receipt per 100 claims", options:{ color:MID }},
     { text:"KILLED — ≈12 CPU-days and ≈2 TB per real brain. Its own pre-registered kill criterion fired.", options:{ color:WARN }}],
    [{ text:"Hardware-bound certification signing", options:{ bold:true, color:INK }},
     { text:"implemented; the physical-key touch clause is unverified — no security key on the build machine", options:{ color:MID }},
     { text:"OPEN", options:{ color:MID }}]],
    { x:M, y:2.45, w:CW, colW:[2.85,5.5,3.71], fontSize:9.5, fontFace:SANS,
      border:{ type:"solid", color:LINE, pt:0.75 }, valign:"top", autoPage:false });
  foot(s,"Each probe had its gate written BEFORE it ran, and none was loosened when the result was wanted for a filing.\nWe are showing three failures on purpose: a research claim is worth exactly what its discipline is worth, and unresolved technical uncertainty is what this programme exists to fund.");
}

/* 8 ─ the product in one moment */
{
  const s = slide();
  kicker(s,"What a governed agent actually does");
  title(s,"The moment the whole thing exists for.",null,0.88,26);
  card(s, M, 2.05, 5.6, 1.2, WARNS, WARNL);
  s.addText([{ text:"TODAY  ", options:{ bold:true, color:WARN, fontFace:MONO, fontSize:9 }},
             { text:"An engineer's agent is asked to add a database migration. It writes what the internet's average project does, because that is what it was trained on.", options:{ color:MID }}],
    { x:M+0.28, y:2.22, w:5.05, h:0.95, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
  body(s,"Nobody finds out until review, or until the migration runs. And when someone asks afterwards whether it followed the standard, the only answer available is somebody's recollection.",
    { x:M, y:3.4, w:5.6, h:0.9, fontSize:10.5 });
  card(s, 6.85, 2.05, 5.83, 1.2, GOODS, GOODL);
  s.addText([{ text:"GOVERNED  ", options:{ bold:true, color:GOOD, fontFace:MONO, fontSize:9 }},
             { text:"The agent fetches the team's certified migration rule over MCP before it writes, and applies it with the quote still attached.", options:{ color:MID }}],
    { x:7.13, y:2.22, w:5.28, h:0.95, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
  body(s,"What comes back is not a summary. It is the rule, the line it was quoted from, the human who approved it, and a proof the artifact was not altered afterwards.",
    { x:6.85, y:3.4, w:5.83, h:0.9, fontSize:10.5 });
  s.addText([{ text:"One served claim, field by field.", options:{ bold:true, color:INK }},
             { text:"   src/praxis/brain/mcp_server.py", options:{ color:DIM, fontFace:MONO, fontSize:8.5 }}],
    { x:M, y:4.45, w:CW, h:0.3, fontSize:11.5, fontFace:SANS, margin:0 });
  s.addTable([
    [{ text:"object", options:{ bold:true, color:INK }},
     { text:"the rule, verbatim from the source — never paraphrased, never generated. This is the invariant the build fails closed on.", options:{ color:MID }}],
    [{ text:"evidence_url", options:{ bold:true, color:INK }},
     { text:"permalink to the exact comment or line it was quoted from", options:{ color:MID }}],
    [{ text:"certifier", options:{ bold:true, color:INK }},
     { text:"the named human who approved it, and when", options:{ color:MID }}],
    [{ text:"proof", options:{ bold:true, color:INK }},
     { text:"inclusion proof against the sealed root — checkable by a script that never imports our code", options:{ color:MID }}]],
    { x:M, y:4.8, w:CW, colW:[2.1,9.96], fontSize:10, fontFace:SANS,
      border:{ type:"solid", color:LINE, pt:0.75 }, rowH:0.32, valign:"middle" });
  foot(s,"This is the MECHANISM, running on our own corpus and on astral-sh/ruff — not a customer anecdote.\nExternal users remain zero; slide 12 keeps that list.");
}

/* 9 ─ market & model */
{
  const s = slide();
  kicker(s,"Who buys it, and how it earns");
  title(s,"Sold to the people accountable for standards\nthey cannot enforce.",null,0.86,24);
  body(s,"ICP: a 50–500 person engineering organisation that has rolled out AI coding agents in the last 12 months AND has written standards. Buyer: VP Engineering or Head of Platform. Champion: the architect watching agents ignore the standards they wrote.",
    { x:M, y:2.5, w:5.6, h:1.4 });
  body(s,"Qualifying question, answerable by our pre-check in one command: do you have your conventions written down? That makes the extraction boundary a sales asset, not a hidden risk.",
    { x:M, y:3.95, w:5.6, h:1.1 });
  body(s,"Model: per-seat B2B; free for individual developers; hosted serving is the margin — our cloud runs no inference, so gross margin is hosting, not GPU. Every certification by anyone upgrades everyone's agent, so value grows with team size, not usage.",
    { x:M, y:5.1, w:5.6, h:1.3 });
  // Left column only: the right column runs to y=6.85 (table + closing line).
  s.addText([{ text:"Better models do not erode this. ", options:{ bold:true, color:INK }},
             { text:"A perfect agent still cannot prove to an auditor that it was perfect — attestation is orthogonal to capability.", options:{ color:MID }}],
    { x:M, y:6.42, w:5.6, h:0.45, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
  card(s, 6.85, 2.45, 5.83, 0.95, ACCS, ACCL);
  s.addText([{ text:"If agent governance becomes a required control the way SOC 2 did, this is a category and not a niche ", options:{ bold:true, color:INK }},
             { text:"-- every organisation deploying agents at scale would need one. We cannot prove that yet. What would: one organisation paying for the audit trail rather than the token saving — a question ten customer conversations answer and no spreadsheet can.", options:{ color:MID }}],
    { x:7.1, y:2.58, w:5.33, h:0.75, fontSize:10, fontFace:SANS, margin:0, lineSpacing:13 });
  card(s, 6.85, 3.48, 5.83, 0.66, WARNS, WARNL);
  s.addText([{ text:"No customer has been quoted a price. ", options:{ bold:true, color:INK }},
             { text:"Every input below is an assumption, and is labelled one.", options:{ color:MID }}],
    { x:7.1, y:3.6, w:5.33, h:0.5, fontSize:10, fontFace:SANS, margin:0, lineSpacing:13 });
  s.addTable([
    [{ text:"Price / seat / month", options:{ bold:true, color:INK }},{ text:"$25   UNTESTED", options:{ color:WARN }}],
    [{ text:"Seats per customer", options:{ bold:true, color:INK }},{ text:"80   UNTESTED", options:{ color:WARN }}],
    [{ text:"Annual contract value", options:{ bold:true, color:INK }},{ text:"$24,000  (derived)", options:{ color:MID }}],
    [{ text:"Customers → $250k ARR", options:{ bold:true, color:INK }},{ text:"≈10", options:{ color:INK, bold:true }}],
    [{ text:"Customers → $1M ARR", options:{ bold:true, color:INK }},{ text:"≈42", options:{ color:MID }}]],
    { x:6.85, y:4.28, w:5.83, colW:[3.0,2.83], fontSize:10, fontFace:SANS,
      border:{ type:"solid", color:LINE, pt:0.75 }, rowH:0.33, valign:"middle" });
  body(s,"Ten customers is a credible seed business and a plausible 18-month target.",
    { x:6.85, y:5.95, w:5.83, h:0.9, color:INK, fontSize:11 });
}

/* 10 ─ team */
{
  const s = slide();
  kicker(s,"Team");
  title(s,"Judge us on what we shipped, not on our resumes.",null,0.88,24);
  card(s, M, 2.12, CW, 0.98, ACCS, ACCL);
  s.addText([{ text:"One engineer. Three months. Nothing to a deployed system: ", options:{ bold:true, color:INK }},
             { text:"the whole compile-certify-seal-serve loop, tested, sealed, and serving live. That is what we would have you look at first.", options:{ color:MID }}],
    { x:M+0.28, y:2.26, w:CW-0.56, h:0.75, fontSize:11, fontFace:SANS, margin:0, lineSpacing:15 });
  body(s,"Prabhakaran S. — technical co-founder, full-time. B.Tech CSE with an AI/ML specialisation. Three months full-time since May 2026. Every line of production code to date is his own.",
    { x:M, y:3.3, w:5.6, h:0.75 });
  s.addText([{ text:"Building Tracking Resilience in ADAS: A Memory-Based Approach using LC-YOLO and Temporal Buffers", options:{ italic:true, color:INK }},
             { text:" — accepted for publication, SCITEPRESS, camera-ready submitted.", options:{ color:MID }},
             { text:"\ncomputer vision / ADAS", options:{ color:DIM, fontFace:MONO, fontSize:8.5 }}],
    { x:M, y:4.1, w:5.6, h:1.1, fontSize:11, fontFace:SANS, margin:0, lineSpacing:15, valign:"top" });
  body(s,"Athithya S A — Chief Business Officer, co-founder, part-time. Final-year student, SRM Institute of Science & Technology, Chennai. Owns go-to-market.",
    { x:6.85, y:3.3, w:5.83, h:0.75 });
  s.addText([{ text:"Real-Time Detection of DDoS Detection and Mitigation by Hybrid Particle Swarm Optimization with CNN and LSTM", options:{ italic:true, color:INK }},
             { text:" — IEEE, ICCECE 2026, 6 February 2026; third of six authors.", options:{ color:MID }},
             { text:"\nDOI 10.1109/ICCECE69715.2026.11492794 · network-security ML", options:{ color:DIM, fontFace:MONO, fontSize:8.5 }}],
    { x:6.85, y:4.1, w:5.83, h:1.1, fontSize:11, fontFace:SANS, margin:0, lineSpacing:15, valign:"top" });
  card(s, M, 5.32, CW, 0.62, WARNS, WARNL);
  s.addText([{ text:"Both papers are in other domains ", options:{ bold:true, color:INK }},
             { text:"— evidence of research execution, not of Eldrion's technology. Titles quoted exactly as published.", options:{ color:MID }}],
    { x:M+0.28, y:5.43, w:CW-0.56, h:0.45, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
  body(s,"Status, plainly: one co-founder is part-time and finishing his degree, so the go-to-market gap is owned, not closed. The company is not yet incorporated (Chennai registration in progress). There is no DPIIT recognition, no filed patent, and zero paying customers and zero confirmed users. All of it is built; none of it is sold.",
    { x:M, y:6.05, w:CW, h:0.8, fontSize:10.5 });
}

/* 11 ─ the ask */
{
  const s = slide(true);
  emblem(s,true);
  kicker(s,"The ask",true);
  title(s,"A PATHFINDER seat — and the 12–18 months\nto answer the two questions we cannot.",true,0.88,26);
  body(s,"We meet PATHFINDER's published bar today: TRL 3 and above, with a working prototype well past MVP. What we do not have is a market answer — which is the correct thing to be missing at this stage, and the one thing that cannot be built alone.",
    { x:M, y:2.75, w:6.5, h:0.7, color:"E2E9F0" });
  bullets(s,[
    "First real users. The product is built and unsold. That is the gap, and it is the one incubation exists to close.",
    "Run the span-selection ranker experiment — expand labels beyond the corpora we hold, train, benchmark leave-one-repository-out. This turns slide 6 from a measured problem into a measured result, and is the prerequisite for the TNDTSP deep-tech track.",
    "Clearances and legal help — incorporation, DPIIT recognition and the provisional filing are all pending and all on the critical path.",
    "Managerial mentorship. Our weakness is commercial, not technical, and we would rather say so than be found out."],
    { x:M, y:3.55, w:6.5, h:2.6, color:DMID, fontSize:11 });
  s.addTable([
    [{ text:"Working prototype / MVP", options:{ color:"FFFFFF" }},{ text:"MET — deployed, tested", options:{ color:"5FC4CF" }}],
    [{ text:"TRL 3+", options:{ color:"FFFFFF" }},{ text:"MET", options:{ color:"5FC4CF" }}],
    [{ text:"Deep / emerging tech", options:{ color:"FFFFFF" }},{ text:"MET", options:{ color:"5FC4CF" }}],
    [{ text:"Incorporation", options:{ color:"FFFFFF" }},{ text:"IN PROGRESS — Chennai", options:{ color:"E0A179" }}],
    [{ text:"DPIIT recognition", options:{ color:"FFFFFF" }},{ text:"NOT GRANTED — drafted", options:{ color:"E0A179" }}],
    [{ text:"Provisional patent", options:{ color:"FFFFFF" }},{ text:"NOT FILED — drafted", options:{ color:"E0A179" }}],
    [{ text:"Revenue / users", options:{ color:"FFFFFF" }},{ text:"ZERO", options:{ color:"E0A179" }}]],
    { x:7.9, y:2.75, w:4.78, colW:[2.55,2.23], fontSize:10.5, fontFace:SANS,
      border:{ type:"solid", color:"22383D", pt:0.75 }, rowH:0.34, valign:"middle" });
  body(s,"eldrion.in · Chennai, Tamil Nadu\nWe have not put a rupee figure on this slide because we would rather match what iTNT actually offers at this stage than anchor on a round number.",
    { x:7.9, y:5.35, w:4.78, h:0.9, color:DMID, fontSize:10.5 });
}

/* 12 ─ appendix */
{
  const s = slide();
  kicker(s,"Appendix · what is not done, and how each gets answered");
  title(s,"The list we keep so a reviewer does not have to find it.",null,0.88,24);
  bullets(s,[
    "No user has been confirmed. The product was sent to one prospective design partner on 2026-07-28; installation and usage were never verified. The honest external-user count is zero. Closing it is Phase 0, and the first thing incubation buys.",
    "Extraction does not generalise yet — slide 6. The ranker that might fix it is designed, not run.",
    "Three of four research probes failed their own gates — slide 7 — and each ships wired into nothing. There is no policy gateway and no zero-knowledge-verified compilation in the product. Each kill criterion is on the record, so a failed probe cannot quietly return as a claim we did not earn.",
    "The document medium rests on one corpus. 0.525 on kubernetes/community is a single data point, not a medium-wide claim. A second document corpus needs no new method — it is the smallest experiment that settles it."],
    { x:M, y:2.3, w:5.6, h:3.4 });
  bullets(s,[
    "Two connectors are implemented and tested against documented payload shapes but never exercised against a live workspace (Confluence, Jira). Both unblock with the first partner workspace.",
    "Certification identity is local today. The approval chain proves self-consistency, not authorship, until hardware key signing binds it.",
    "Deep-tech attribute (iv) does not hold. The TNDTSP notification asks for high capital and infrastructure requirements; we are a two-person software project. PATHFINDER is what we qualify for today — not the deep-tech grant track."],
    { x:6.85, y:2.3, w:5.83, h:3.0 });
  card(s, 6.85, 5.5, 5.83, 0.85, ACCS, ACCL);
  s.addText([{ text:"Why this slide exists: ", options:{ bold:true, color:INK }},
             { text:"the product argues that claims should carry their evidence; a deck that did not hold itself to that would argue against its own thesis. Every item above has a known way to be answered — that is the difference between a list of doubts and a list of work, and it is what the twelve to eighteen months are for.", options:{ color:MID }}],
    { x:7.13, y:5.67, w:5.28, h:0.6, fontSize:10.5, fontFace:SANS, margin:0, lineSpacing:14 });
}

p.writeFile({ fileName: process.argv[2] || "pitch_deck.pptx" })
 .then(f => console.log("wrote", f, "-", n, "slides"));
