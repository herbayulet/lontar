<p align="center">
  <img src="assets/wordmark.svg" alt="Lontar: work that proves itself" width="560">
</p>

<p align="center">
  <a href="https://github.com/herbayulet/lontar/actions/workflows/test.yml"><img src="https://github.com/herbayulet/lontar/actions/workflows/test.yml/badge.svg" alt="Test status"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776ab" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/idle-23%20MB-2f6f5e" alt="About 23 MB idle">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-e0a15c" alt="License: MIT"></a>
</p>

<p align="center">
  <strong>A local control plane for AI-assisted work.</strong><br>
  Not another chat-memory plugin.
</p>

Most tools of this kind record what you said. Lontar tracks what your project *is*:
a file index, a task list that only turns green when a machine check passes,
design documents that must be complete, and a training loop that improves a skill
and proves it with numbers.

Memory is one module here, not the whole product. Everything is served over MCP,
so Claude Desktop, Claude Code, OpenCode, Cursor, Gemini CLI, and Zed read the
same state. And nothing runs
in the background: no daemon, no watcher, no embedding model, no GPU. One MCP
process uses about 23 MB idle.



<p align="center">
  <img src="assets/demo.gif" alt="Demo: a task fails, the check runs, the task turns green, one note is saved and found" width="900">
</p>
Python standard library only. Windows, macOS, Linux. No cloud, no account, no API key.

[![test](https://github.com/herbayulet/lontar/actions/workflows/test.yml/badge.svg)](https://github.com/herbayulet/lontar/actions/workflows/test.yml)
[![license](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![python](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)

[Bahasa Indonesia](README.id.md)

## What it actually does

| Capability | The point |
|---|---|
| **Project index and brief** | A few hundred words about the repo instead of dumping 50 files |
| **Task ledger** | `done` only when its check exits 0. `--force` is recorded, never hidden |
| **Design docs gate** | Fourteen documents; `check` fails while a section is empty |
| **Skill training loop** | Rewrite a skill from measured failures, keep it only if validation improves |
| **Arena** | Head-to-head numbers. Exit 0 only on a real win |
| **Shared memory** | One SQLite file, served to every MCP client |
| **Weekly digest** | Official RSS, no scraping, no paid API |

## Quick start

macOS / Linux, with Python 3.10+:

```bash
curl -fsSL https://raw.githubusercontent.com/herbayulet/lontar/main/install.sh | sh
```

Windows, PowerShell with Python 3.10+:

```powershell
irm https://raw.githubusercontent.com/herbayulet/lontar/main/install.ps1 | iex
```

No Python? Download a binary from [Releases](https://github.com/herbayulet/lontar/releases):
`lontar-windows.exe`, `lontar-macos`, or `lontar-linux`.

From source:

```bash
git clone https://github.com/herbayulet/lontar
cd lontar
python3 src/memory.py init
python3 src/project.py index --project .
python3 src/project.py brief --project .
python3 src/demo.py --fast
```

Windows: `python` instead of `python3`. The npm package is prepared but not
published yet; use one of the paths above.

Want the dashboard as a local page with a URL?

```bash
python3 src/dashboard.py --serve
```

It prints `http://127.0.0.1:8766/`, opens your browser, and rebuilds the page on
every load. No Live Server extension needed.

All install paths, uninstall, and troubleshooting: [docs/INSTALL.md](docs/INSTALL.md).

## Why not just chat memory

| | Chat memory tools | Lontar |
|---|---|---|
| What is stored | prompts and summaries | project state, tasks, checks, skills |
| When it is written | on every turn, summarized | prompts appended as-is; one short note when a task ends |
| What proves it worked | nothing | exit codes, scores, `arena.json` |
| Scope | one app | every MCP client |
| Can it say "all tasks done" wrongly | yes | no, the report stays red |

If you only want a notebook for conversations, a smaller tool is fine. Lontar is for work that has to finish and be verified.

<p align="center">
  <img src="assets/architecture.svg" alt="Assistants talk to Lontar over MCP; Lontar holds memory, project index, tasks, and docs in one SQLite file" width="880">
</p>

## Tasks that cannot lie

Giving an agent five tasks and getting only the easiest one finished is a harness bug, not a model bug. The ledger fixes it.

```bash
python3 src/tasks.py add "Client report ready" --check "test -f report.pdf"
python3 src/tasks.py add "Call the accountant" --manual
python3 src/tasks.py check
python3 src/tasks.py report
```

- `check` runs the command inside the project. Exit 0 means pass.
- `done` refuses to change status when the check fails.
- `--force` records `forced`, so a pressured shortcut stays visible.
- `report` exits non-zero while anything is unfinished.

## Training loop for skills

<p align="center">
  <img src="assets/coach-en.svg" alt="Skill training loop: run tasks, collect failures, rewrite candidates, validation gate, accept or reject, emit skill.card.md" width="900">
</p>

```bash
python3 src/coach.py --skill skill.md --tasks tasks.json --out runs/today --candidates 2
```

1. Run the training tasks with the current skill.
2. Ask the model for several rewrites based on the failures.
3. Score every candidate on training and on a held-out validation set.
4. Keep a candidate only when validation improves, or when it ties with fewer tokens.
5. Emit `skill.best.md` and `skill.card.md`.

The card is the receipt:

```
| Tugas latih            | 8 |
| Tugas validasi         | 3 |
| Kandidat diterima      | 2 |
| Skor latih akhir       | 0.88 |
| Skor validasi akhir    | 0.67 |
```

Then put it against the original skill and, if you have one, another tool:

```bash
python3 src/arena.py --skill skill.md --tasks tasks.json --out runs/arena --opponent-cmd "your-tool"
```

`arena.py` exits 0 only when your coached skill wins by `--min-gain` and does not lose to the opponent. No numbers, no claim.

## Documents that must be complete

```bash
python3 src/blueprint.py new --out docs/blueprint --name "My App"
python3 src/blueprint.py check --dir docs/blueprint
```

| File | Stands for | What it answers |
|---|---|---|
| `BRD.md` | Business Requirements Document | Why this exists, for whom, and what success means |
| `PRD.md` | Product Requirements Document | What gets built, for which users, with what metrics |
| `SRS.md` | Software Requirements Specification | Testable functional and non-functional requirements |
| `SAD.md` | Software Architecture Document | Architecture decisions, components, security, risks |
| `HLD.md` | High Level Design | Big picture, data flow, deployment, observability |
| `LLD.md` | Low Level Design | Modules, functions, algorithms, error handling |
| `DDD.md` | Domain Driven Design | Shared language, entities, aggregates, bounded contexts |
| `API.md` | API Specification | Endpoints, auth, request and response schemas, errors |
| `UIUX.md` | UI and UX Specification | Flows, wireframes, type, colour, accessibility |
| `TDD.md` | Test Design Document | Unit, integration, end-to-end strategy and exit criteria |
| `TESTPLAN.md` | Test Plan | Case matrix, data, devices, schedule, roles, reporting |
| `DEVPLAN.md` | Development Plan | Milestones, order, estimates, definition of done |
| `RUNBOOK.md` | Operations Runbook | Deploy, rollback, monitoring, alarms, common incidents |
| `DRP.md` | Disaster Recovery Plan | RTO and RPO, backups, recovery drills, communication |

Every required section is enforced; empty sections fail the check.

## Everything else

| Command | Purpose |
|---|---|
| `memory.py` | Notes, FTS5 search, MCP stdio and HTTP with a bearer token |
| `project.py` | Folder index: symbols, headings, summaries. `allow` controls MCP access |
| `dashboard.py` | One page: tasks and recent notes. `--serve` gives a local URL, refreshed on every load |
| `news.py` | Weekly RSS digest, deduplicated, six items per source |
| `local.py`, `setup.py` | Detect RAM and VRAM, suggest an Ollama model that fits |
| `install.py` | Write the Claude Desktop config, with backup, no admin rights |

## Parameters, in plain words

<p align="center">
  <img src="assets/brain-en.svg" alt="Dense model lights every weight; mixture of experts loads every weight but activates only a few per token" width="900">
</p>

A parameter is a weight: one learned number. The graph above draws groups of weights as points and connections as lines.

- **Dense** uses every weight for every token.
- **Mixture of experts** loads every weight but routes each token through a few experts. It saves compute, not memory.
- More parameters do not automatically mean smarter. Training data and architecture decide most of it.

Run `python3 src/local.py` to see what this machine can hold. It reads RAM and VRAM, then prints a size class and an Ollama command. On a 16 GB laptop with no dedicated GPU you get a 4B to 8B class at Q4, not a trillion-parameter model.

## Which assistants can read local files

| Assistant | Local folders | How |
|---|---|---|
| Claude Desktop | yes | `python src/install.py --claude`, restart |
| OpenCode | yes | add the MCP entry |
| Cursor, Zed | yes | same stdio command |
| Claude web, ChatGPT web, Gemini app | no | upload an export |
| ChatGPT desktop | remote only | HTTPS tunnel plus a paid plan |

`python src/memory.py serve --http` prints a URL and a token; it binds to `127.0.0.1` and rejects requests without `Authorization: Bearer`.

## Session awareness

Ask "do you remember what we decided last time?" and the assistant looks it up
itself; you never name a tool. Behind the scenes `session_context` returns the
connected client, the folder, the last notes, and the last readable local
transcript. It cannot read the chat history of Claude Desktop, ChatGPT, or
Gemini: those live inside the apps with no supported API. See
[docs/SESSIONS.md](docs/SESSIONS.md).

## Privacy

- Local SQLite and local files. No telemetry.
- Notes are private unless marked `public`.
- Only folders added with `project.py allow` are readable through MCP.
- The indexer skips `.env`, private keys, `node_modules`, and build output.
- Never commit `memory.db`.

## Test

```bash
for t in tests/test_*.py; do python3 "$t" || break; done
```

The same suite runs on Linux, macOS, and Windows in CI.

## Status

Early. Memory, project index, tasks, dashboard, coach, arena, blueprint, and news are implemented and tested. The arena has not yet been run against another skill optimizer, so no comparative claim is made anywhere in this repository.

What is tested, measured, and still open: [docs/QA.md](docs/QA.md).

## License

MIT.
