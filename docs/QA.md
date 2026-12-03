# Quality checks

What is tested automatically, what was measured by hand, and what is still open.
Snapshot: 3 December 2026, version 0.4.0.

## Run everything

```bash
for t in tests/test_*.py; do python3 "$t" || break; done
node integrations/opencode/plugin.test.mjs
```

CI runs the same on Ubuntu and Windows with Python 3.10 and 3.12, and on
macOS with Python 3.12. macOS runners are scarce; one version keeps the signal.

## Covered by tests

| Area | Test | Checks |
|---|---|---|
| Memory | `test_memory.py` | add, dedupe, search, export visibility, MCP stdio, HTTP auth, aliases, prompt capture |
| Data safety | `test_security.py` | DB 600 and folder 700, capture opt-out, row cap, 2000-char cap, malformed FTS, unicode, index skips `.env`/keys/agent folders and symlinks, allow-list does not leak sibling prefixes, transcript project isolation, secrets redacted in prompts, notes, traces, and task evidence |
| Installer | `test_install.py` | Claude config backup, OpenCode MCP entry, JSONC comments preserved, idempotent, uninstall, frozen-binary mode |
| Plugin | `plugin.test.mjs` | context injected once, two prompts captured through one worker, empty prompt ignored |
| Scale | `test_scale.py` | 300 files, reindex, search, brief size, 3 MB file skipped |
| Concurrency | `test_concurrency.py` | 4 writers plus prompt capture on one database, no lock errors |
| CLI | `test_cli.py` | help, local probe, tasks, unknown command, `serve` over stdio |
| Tasks | `test_tasks.py` | check fails, done refused, forced visible, report exit codes, stale evidence after files change |
| Traces | `test_traces.py` | check writes pass/fail labels, filter, stats, JSONL export |
| Promotion gate | `test_optimize.py` | candidate from an external optimizer is accepted only on validation gain; rejected run exits non-zero |
| Migration | `test_migration.py` | old database gets the new column, one backup is made, fresh database starts at the current version |
| Benchmark | `test_benchmark.py` | runner records pass rate, tokens, failures, and repeats |
| MCP | `test_mcp.py` | protocol negotiation, tool annotations, tool errors return `isError`, version matches `package.json`, connections closed per call |
| Claims | `test_claims.py` | every README claim passes, the table lists them all, a missing check fails, token budget and brief size hold |
| Others | arena, coach, blueprint, dashboard, demo, news, transcripts | module behaviour without network or model |

## Measured by hand

| Metric | Value | How |
|---|---|---|
| MCP process idle | 22.9 MB | `/proc/<pid>/status` after initialize |
| Session context (`begin`) | 0.11 s, 24 MB transient, max 2,600 chars | `time`, empty project |
| Prompt capture | 0.11 s per process | `time`, one insert |
| 20 prompts, plugin worker | 114 ms total | same process, JSON lines |
| 20 prompts, separate processes | 2,002 ms total | one `memory.py prompt` each |
| Index 300 small files | 0.08 s, 0.3 MB | `test_scale.py` |
| Index real repo (498 files) | 1.5 s | `cariproperti-cms` |
| Package | 47 files, 175 KB | `npm pack --dry-run` |

## Still open

- No physical Windows test of the npm installer or the desktop launcher.
- Hook API is undocumented; a client update can stop injection and capture.
  MCP tools keep working.
- Prompt capture redacts common secrets (keys, tokens, passwords, bearer tokens,
  private-key blocks, URL credentials) on a best-effort basis. It is not
  exhaustive; turn it off with `LONTAR_CAPTURE=0` if that is not enough.
- The HTTP MCP server has no rate limit or TLS. It binds to 127.0.0.1 and needs
  the bearer token from `~/.agent-harness/http_token`.
- Only forward, additive migrations are tested. There is no downgrade path; keep
  the automatic `.bak-*` file until you are sure the new version is fine.
- No independent benchmark has been run yet. The runner and rules exist, but no
  published result and no third-party rerun. No claim is made that it beats
  another tool.
- Coach, arena, optimize, blueprint, and news are experimental. The CLI says so
  on every run; their interfaces can change.
- MCP is implemented on the 2025-06-18 handshake revision, with 2025-11-25
  accepted. The 2026-07-28 revision (`server/discover`, per-request version) is
  not implemented; current clients still reach it through backward compatibility.
