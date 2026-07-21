# Provenance — vendored from anthropics/skills

`agent-skills-spec.md` and `SKILL-template.md` are copied verbatim from
[anthropics/skills](https://github.com/anthropics/skills) (`spec/agent-skills-spec.md`,
`template/SKILL.md`), cloned 2026-07-22.

**License:** the repo has no root LICENSE. Its README states the open skills are
Apache-2.0; only the document skills (`docx`, `pdf`, `pptx`, `xlsx`) are
source-available and were **not** vendored. `LICENSE.txt` here is the Apache-2.0
text carried with the sibling `mcp-builder`/`skill-creator` skills, and covers this
reference material.

**Why vendored:** the Agent Skills spec is the target output format for the praxis
distiller (S2) — certified skills must conform so they execute in any adopting
runtime (Claude Code, Cursor, Copilot, Codex, Gemini CLI). Reference only; not
praxis product code.

`.claude/skills/mcp-builder` and `.claude/skills/skill-creator` were vendored from
the same clone (each retains its own Apache-2.0 `LICENSE.txt`) as builder tooling
for S2 (skill authoring) and S3 (MCP server best-practices + `evaluation.md` rubric).
