# Changelog

How versions and tags are handled: [docs/VERSIONING.md](docs/VERSIONING.md).
What each version must prove before the next: [docs/ROADMAP.md](docs/ROADMAP.md).

## 0.4.1

- Windows: connect Claude Desktop by opening one `lontar-windows.mcpb` file. The
  bundle carries `lontar-windows.exe`, so there is no Python install and no
  config file to edit. CI builds it from the tagged binary and attaches it to
  the release. The manifest version is checked against `package.json`.

## 0.4.0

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

## 0.3.0

First tagged release after the rename to Lontar. No `v0.2.0` tag exists: the
package version was bumped to 0.2.0 in a commit, then to 0.3.0 before any tag or
release was made. From here, one version per tag, and this file is updated in the
same commit as the bump.

- npm package layout, `bin/lontar.js` launcher, PyInstaller builds for Windows,
  macOS, and Linux.
- Local prompt capture with redaction, plus optional auto-context hooks for
  OpenCode and Claude Code.
- Tool names `remember`, `recall`, `read_note`, `memory_status`,
  `session_context`, `read_last_chat`, with aliases for the old names.
- Local transcript reading for OpenCode and Claude Code.
- English demo, wordmark, and diagrams.

## 0.2.0

Never released. The version existed in `package.json` between 0.1.0 and 0.3.0;
there is no tag and no artifact. Listed here so the gap is not a mystery.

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
