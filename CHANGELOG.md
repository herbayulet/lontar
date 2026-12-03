# Changelog

## Unreleased

- Stale evidence: a pass records a project fingerprint and `report` fails once
  files change.
- Failure traces: every check writes project, task, agent, model, skill, command,
  outcome, and evidence, with secrets redacted.
- Versioned schema with an automatic `memory.db.bak-<time>` before migration.
- Prompt injection boundary: injected context is wrapped in `<lontar-context>`
  and `<untrusted-data>`, and closing tags from content are stripped.
- MCP: protocol negotiation, tool annotations, tool errors returned as
  `isError`, one SQLite connection per call.
- Redaction covers notes and task evidence, not only prompts and traces.
- OpenCode plugin keeps one Python worker per session; 20 prompts cost 114 ms
  instead of 2,002 ms.
- `optimize.py`: external optimizers may propose a skill, Lontar promotes only
  on validation gain.
- `benchmarks/run.py`: pass rate, tokens, time, repeats, and a held-out split.
- `src/claims.py`: nine README claims, each with the command that proves it.
- Blueprint sections need a real sentence; placeholders fail.
- Coach, arena, optimize, blueprint, and news are marked experimental.

## 0.1.0

First public cut.

- Local memory with SQLite FTS5, MCP stdio and HTTP (bearer token).
- Project index and `brief`.
- Task ledger where `done` requires a passing check; `--force` is recorded separately.
- Fourteen design documents with a completeness gate.
- Skill training loop with validation gates, multiple candidates, and `skill.card.md`.
- Arena for head-to-head scoring; exits non-zero unless the coached skill wins.
- Weekly RSS digest from official feeds.
- Local model sizing from RAM and VRAM, plus an Ollama config snippet.
- Installer for Claude Desktop with backup; one-file build for Windows, macOS, Linux.
- Demo script that runs the whole loop in a temporary directory.
