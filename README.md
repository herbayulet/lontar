<p align="center">
  <img src="assets/wordmark.svg" alt="Lontar" width="560">
</p>

<p align="center">
  Every assistant keeps its own memory. Lontar gives them one notebook, on your machine.<br>
  Claude Desktop, OpenCode, Cursor, Zed read and write the same notes.<br>
  Python standard library only. No cloud, no account, no API key.
</p>

<p align="center">
  <a href="https://github.com/herbayulet/lontar/actions/workflows/test.yml"><img alt="test" src="https://github.com/herbayulet/lontar/actions/workflows/test.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="license" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="python" src="https://img.shields.io/badge/python-3.10%2B-3776ab.svg">
  <img alt="platform" src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg">
  <a href="https://github.com/herbayulet/lontar/stargazers"><img alt="stars" src="https://img.shields.io/github/stars/herbayulet/lontar"></a>
</p>

<p align="center">
  English | <a href="README.id.md">Bahasa Indonesia</a>
</p>

<p align="center">
  <img src="assets/flow.svg" alt="brief, search, work, note" width="860">
</p>

**Remember the decision, not the transcript.**

```
session 1   memory_add     "publish on Tuesdays, queue is empty before review"  -> #12
session 2   memory_search  "publish"                                             -> #12 hit
```

The agent writes one short note when a task ends. Next week, in another app, it searches that note instead of asking you to explain again.

## Why this exists

- **One memory, many assistants.** Notes are served over MCP, so Claude Desktop, OpenCode, Cursor, and Zed share the same file.
- **Cheap by design.** One note per task, under 700 characters. No prompt logging, no transcript dumping.
- **Nothing leaves the machine.** Local SQLite, local files, no telemetry.
- **No dependencies.** No pip install, no virtualenv, no Node, no build step.

<p align="center">
  <img src="assets/architecture.svg" alt="Assistants talk to Lontar over MCP; Lontar stores memory, project index, tasks, docs in one SQLite file" width="880">
</p>

## Quick start

```bash
git clone https://github.com/herbayulet/lontar
cd lontar
python3 memory.py init
python3 memory.py add "Decision: publish on Tuesdays" --tags posting --project drama
python3 memory.py search "publish"
```

Windows: use `python` instead of `python3`.

Notes live in `~/.agent-harness/memory.db` (`%USERPROFILE%\.agent-harness\memory.db` on Windows). Change it with `AGENT_HARNESS_HOME`.

## Connect an assistant

| Assistant | Reads local folders | Setup |
|---|---|---|
| Claude Desktop | yes | `python install.py --claude`, then restart |
| OpenCode | yes | add the MCP entry from the docs |
| Cursor, Zed | yes | same stdio command |
| Claude web, ChatGPT web, Gemini app | no | upload an export instead |
| ChatGPT desktop | remote only | public HTTPS tunnel plus a paid plan |

Claude Desktop config, written for you by the installer:

```json
{
  "mcpServers": {
    "lontar": {
      "command": "python3",
      "args": ["/absolute/path/to/lontar/memory.py", "serve"]
    }
  }
}
```

For remote clients, `python memory.py serve --http` prints a URL and a token. It binds to `127.0.0.1` and refuses requests without `Authorization: Bearer <token>`.

## What is inside

| Command | What it does |
|---|---|
| `memory.py` | Notes with FTS5 search, MCP stdio and HTTP |
| `project.py` | Index a folder: symbols, headings, summaries. `brief` prints a few hundred words instead of dumping files |
| `tasks.py` | A task is done only when its check exits 0. `--force` is recorded separately |
| `dashboard.py` | One static HTML page with tasks and recent notes |
| `blueprint.py` | 14 design docs: BRD, PRD, SRS, SAD, HLD, LLD, DDD, API, UIUX, TDD, TESTPLAN, DEVPLAN, RUNBOOK, DRP |
| `coach.py` | Rewrite a skill from its failures, keep the rewrite only if validation improves |
| `arena.py` | Head-to-head: original skill vs coached skill vs an opponent. Exit 0 only on a real win |
| `news.py` | Weekly digest from official RSS. No scraping, no paid API |
| `local.py`, `setup.py` | Detect RAM and VRAM, suggest an Ollama model that fits |
| `install.py` | Writes the Claude Desktop config, with a backup, no admin rights |

### Tasks that cannot lie

```bash
python3 tasks.py add "Client report ready" --check "test -f report.pdf"
python3 tasks.py check
python3 tasks.py report
```

A model can claim five tasks are finished. This ledger cannot: unfinished tasks keep the report red.

### Design docs with a gate

```bash
python3 blueprint.py new --out docs/blueprint --name "My App"
python3 blueprint.py check --dir docs/blueprint
```

`check` fails while a required section is missing or empty, so "the docs are done" becomes a machine answer.

## Privacy

- Everything stays on your machine. No telemetry.
- Notes are private unless marked `public`.
- Only folders added with `project.py allow` can be read through MCP.
- `.env`, private keys, `node_modules`, and build output are skipped by the indexer.
- Do not commit `memory.db`. Export Markdown and JSONL instead.

## Platforms

| | Linux | macOS | Windows |
|---|---|---|---|
| Tests in CI | yes | yes | yes |
| Python 3.10+ | yes | yes | yes |
| One-file binary | yes | yes | yes |

## FAQ

**Is this a model?** No. It stores and serves context. The model stays whatever you already use.

**Does it make my assistant smarter?** It removes the need to re-explain. It does not raise the model's reasoning ceiling.

**Can ChatGPT web read my folders?** No. That is a limit of the product, not of Lontar. Export notes and upload them instead.

**Why not just a Markdown file?** You can use one. Lontar adds search, project index, task checks, and one shared store for several apps.

**What about self-learning?** Two real forms: notes that persist, and `coach.py` rewriting a skill from measured failures. Model weights do not change.

## Contributing

Issues and pull requests are welcome. Run the tests before sending a patch:

```bash
for t in test_*.py; do python3 "$t" || break; done
```

## License

MIT. See [LICENSE](LICENSE).
