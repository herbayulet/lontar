<p align="center">
  <img src="assets/wordmark.svg" alt="Lontar: work that proves itself" width="560">
</p>

<p align="center">
  <a href="https://github.com/herbayulet/lontar/actions/workflows/test.yml"><img src="https://github.com/herbayulet/lontar/actions/workflows/test.yml/badge.svg" alt="Test status"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776ab" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/idle-23%20MB-2f6f5e" alt="About 23 MB idle">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-e0a15c" alt="License: MIT"></a>
</p>

<p align="center"><a href="README.id.md">Bahasa Indonesia</a></p>

Lontar is a local record of your project that your AI assistants share. It keeps
notes, indexes your files, tracks tasks, and runs the checks that decide whether
a task is done. Everything sits in one SQLite file on your disk.

Claude Desktop, Claude Code, OpenCode, Cursor, Gemini CLI, and Zed connect over
MCP and read the same state. Lontar uses only the Python standard library. It
needs no account, no API key, no daemon, no embedding model, and no GPU. One MCP
process uses about 23 MB when idle. It runs on Windows, macOS, and Linux.

**Scope.** The core is one job: resume work with evidence. Memory, project
index, design documents, coach, and arena are separate modules; you can use the
ledger without the documents, or memory without either. It is not an all-in-one
agent platform, and it does not run a model.

<p align="center">
  <img src="assets/demo.gif" alt="Demo: a task fails, the check runs, the task turns green, one note is saved and found" width="900">
</p>

Chat-memory tools store what was said. Lontar also stores where the project
stands: which tasks passed their check, which documents still have empty
sections, and whether a rewritten skill scored better than the old one.

## What it does

| Part | What it does |
|---|---|
| Shared memory | Notes in one SQLite file, searched with FTS5, served to every MCP client |
| Project index | A brief of a few hundred words about the repo, so the assistant does not read 50 files |
| Task ledger | A task becomes `done` when its check exits 0. `--force` works and is recorded |
| Design documents | Profiles of 5, 10, or 14 documents. `check` fails while a required section is empty |
| Skill training | Rewrites a skill from measured failures and keeps the rewrite only if the validation score improves |
| Arena | Compares a skill with the original, or with another tool, by score. Exits 0 only on a win |
| Dashboard | One page with tasks and recent notes |
| Weekly digest | A news summary from official RSS feeds |

## Quick start

macOS or Linux, with Python 3.10+:

```bash
curl -fsSL https://raw.githubusercontent.com/herbayulet/lontar/main/install.sh | sh
```

Windows, PowerShell with Python 3.10+:

```powershell
irm https://raw.githubusercontent.com/herbayulet/lontar/main/install.ps1 | iex
```

Without Python, download a binary from [Releases](https://github.com/herbayulet/lontar/releases):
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

On Windows, use `python` instead of `python3`. The npm package is prepared but
not published yet, so use one of the paths above.

To see the dashboard in a browser:

```bash
python3 src/dashboard.py --serve
```

This prints `http://127.0.0.1:8766/`, opens your browser, and rebuilds the page
on every load. The page follows your system's light or dark setting. For a static
file, use `--out dashboard.html` instead.

Every install path, uninstall steps, and fixes for common errors are in
[docs/INSTALL.md](docs/INSTALL.md).

## Compared with chat-memory tools

| | Chat-memory tools | Lontar |
|---|---|---|
| Stores | prompts and summaries | project state, tasks, checks, skills |
| Written | every turn, summarized | prompts with common secrets redacted, plus one short note when a task ends |
| Evidence | none | exit codes, scores, `arena.json` |
| Works with | one app | every MCP client |
| Unfinished tasks | no check | `report` exits non-zero until every task passes |

If you only want a log of your conversations, a smaller tool does the job.
Lontar is for work that has to finish and be verified.

<p align="center">
  <img src="assets/architecture.svg" alt="Assistants talk to Lontar over MCP; Lontar holds memory, project index, tasks, and docs in one SQLite file" width="880">
</p>

## Task ledger

Give an agent five tasks and it may finish the easiest one and report success.
The ledger ties each task to a command, so the status comes from an exit code
and not from the agent's own word.

```bash
python3 src/tasks.py add "Client report ready" --check "test -f report.pdf"
python3 src/tasks.py add "Call the accountant" --manual
python3 src/tasks.py check
python3 src/tasks.py report
```

- `check` runs each command in the project folder. Exit code 0 is a pass.
- `done` leaves the status unchanged when the check fails.
- `--force` marks the task `forced`, so the shortcut appears in the report.
- `report` exits non-zero while any task is unfinished or its evidence is stale.
- A `--manual` task cannot be machine-checked. You close it yourself.

A passing check proves that a command exited 0 for the current files. It does
not prove the work is correct. Each pass stores a fingerprint of the project
(paths, sizes, mtimes); when files change, the pass is marked `stale` and `report`
fails until you run `check` again.

## Failure traces

Every machine check writes one row: task, agent, model, skill, command, pass or
fail, evidence. No model grades anything; the label is the exit code.

```bash
python3 src/traces.py stats     # pass/fail per agent or skill
python3 src/traces.py list --only fail
python3 src/traces.py export --out dataset.jsonl
```

`tasks.py add --agent producer --model qwen3:8b --skill playbook` attaches those
fields so traces can be grouped. This is the raw material for skill promotion and
for fine-tuning datasets; it is not a model and does not train one.

## Skill training

<p align="center">
  <img src="assets/coach-en.svg" alt="Skill training loop: run tasks, collect failures, rewrite candidates, validation gate, accept or reject, emit skill.card.md" width="900">
</p>

```bash
python3 src/coach.py --skill skill.md --tasks tasks.json --out runs/today --candidates 2
```

1. Run the training tasks with the current skill.
2. Ask the model for several rewrites based on the failures.
3. Score every candidate on the training tasks and on a held-out validation set.
4. Keep a candidate only if validation improves, or ties with fewer tokens.
5. Write `skill.best.md` and `skill.card.md`.

The card lists the scores. Its labels are in Indonesian:

```
| Tugas latih            | 8 |
| Tugas validasi         | 3 |
| Kandidat diterima      | 2 |
| Skor latih akhir       | 0.88 |
| Skor validasi akhir    | 0.67 |
```

To compare the result with the original skill and, if you have one, another tool:

```bash
python3 src/arena.py --skill skill.md --tasks tasks.json --out runs/arena --opponent-cmd "your-tool"
```

`arena.py` exits 0 only if the trained skill beats the original by at least
`--min-gain` and does not lose to the opponent.

## Design documents

```bash
python3 src/blueprint.py new --out docs/blueprint --name "My App" --profile light
python3 src/blueprint.py check --dir docs/blueprint
```

Profiles: `light` (5 docs), `standard` (10), `full` (14, default). `new` records
the profile, so `check` only validates the documents you chose. A small project
does not need all fourteen.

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

Every required section is enforced. An empty section fails the check.

## Other commands

| Command | Purpose |
|---|---|
| `memory.py` | Notes, FTS5 search, MCP over stdio and over HTTP with a bearer token |
| `project.py` | Folder index of symbols, headings, and summaries. `allow` controls MCP access |
| `dashboard.py` | Tasks and recent notes on one page. `--serve` gives a local URL |
| `news.py` | Weekly RSS digest, deduplicated, six items per source |
| `local.py`, `setup.py` | Read RAM and VRAM, suggest an Ollama model that fits |
| `install.py` | Write the Claude Desktop config, with a backup and no admin rights |

## Local models

<p align="center">
  <img src="assets/brain-en.svg" alt="Dense model lights every weight; mixture of experts loads every weight but activates only a few per token" width="900">
</p>

`python3 src/local.py` reads your RAM and VRAM, then prints a model size class
and an Ollama command. A 16 GB laptop with no dedicated GPU gets a 4B to 8B
model at Q4, not a model with a trillion parameters.

A parameter is one learned number, called a weight. A dense model uses every
weight for every token. A mixture-of-experts model loads every weight but sends
each token through a few experts, which saves compute and does not save memory.
More parameters do not guarantee a better model. Training data and architecture
matter too.

## Which assistants can read local files

| Assistant | Local folders | How |
|---|---|---|
| Claude Desktop | yes | `python src/install.py --claude`, then restart |
| Claude Code, Cursor, Gemini CLI | yes | `lontar install --claude-code`, `--cursor`, `--gemini` |
| OpenCode | yes | add the MCP entry |
| Zed | yes | the same stdio command |
| Claude web, ChatGPT web, Gemini app | no | upload an export |
| ChatGPT desktop | remote only | HTTPS tunnel and a paid plan |

`python src/memory.py serve --http` prints a URL and a token. It binds to
`127.0.0.1` and rejects requests without an `Authorization: Bearer` header.

## Session awareness

Ask "do you remember what we decided last time?" and the assistant looks it up
without you naming a tool. `session_context` returns the connected client, the
folder, the last notes, and the last readable local transcript. It cannot read
chat history inside Claude Desktop, ChatGPT, or Gemini, because those apps
offer no supported API. See [docs/SESSIONS.md](docs/SESSIONS.md).

## Privacy

- Everything stays in local SQLite and local files. There is no telemetry.
- Notes are private unless you mark them `public`.
- MCP can read only folders you added with `project.py allow`.
- The indexer skips `.env` files, private keys, `node_modules`, and build output.
- Do not commit `memory.db`.

## Tests

```bash
for t in tests/test_*.py; do python3 "$t" || break; done
```

The same suite runs on Linux, macOS, and Windows in CI.

## Status

Early. Memory, project index, tasks, dashboard, training, arena, blueprint, and
news are implemented and tested. The arena has not been run against another
skill optimizer, so this repository makes no comparative claim.

What is tested, what was measured, and what is still open: [docs/QA.md](docs/QA.md).

## License

MIT.
