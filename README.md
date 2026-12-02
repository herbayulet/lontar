# Lontar

**One local memory for every AI assistant.** Claude Desktop, OpenCode, Cursor, Zed, and anything else that speaks MCP can read and write the same notes.

No cloud. No account. No API key. Python standard library only.

[![test](https://github.com/herbayulet/lontar/actions/workflows/test.yml/badge.svg)](https://github.com/herbayulet/lontar/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)](https://www.python.org/downloads/)

Bahasa Indonesia: [README.id.md](README.id.md)

## The problem

Every assistant keeps its own memory. Claude remembers one thing, ChatGPT another, your editor a third. You repeat yourself, and the context you built last month is gone.

## The fix

One SQLite file on your machine, served to every assistant through a local MCP server.

- **Search that works.** Full-text search, not substring guessing.
- **Private by default.** Each note is `private` unless you mark it `public`.
- **Safe export.** One command produces Markdown for humans and JSONL for re-import. Private notes never leave.
- **No lock-in.** Plain SQLite, plain Markdown, plain JSON. Read it with any tool.
- **No dependencies.** No pip install, no virtualenv. Python 3.10 or newer.

## Quick start

```bash
git clone https://github.com/herbayulet/lontar
cd lontar
python3 memory.py init
python3 memory.py add "Decision: publish on Tuesdays" --tags posting --project drama
python3 memory.py search "publish"
```

Windows: use `python` instead of `python3`.

That is it. Your notes live in `~/.agent-harness/memory.db` (`%USERPROFILE%\.agent-harness\memory.db` on Windows).

## Connect an assistant

Server command:

```
python3 /absolute/path/to/lontar/memory.py serve
```

### Claude Desktop

Edit `claude_desktop_config.json`:

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "memory": {
      "command": "python3",
      "args": ["/absolute/path/to/lontar/memory.py", "serve"]
    }
  }
}
```

Restart Claude Desktop. Four tools appear: `memory_add`, `memory_search`, `memory_get`, `memory_stats`.

### OpenCode

In `~/.config/opencode/opencode.jsonc`:

```jsonc
{
  "mcp": {
    "memory": {
      "type": "local",
      "command": ["python3", "/absolute/path/to/lontar/memory.py", "serve"]
    }
  }
}
```

### Cursor and Zed

Same stdio command. Cursor: `~/.cursor/mcp.json`. Zed: `settings.json`, section `context_servers`.

### ChatGPT desktop

ChatGPT desktop talks to remote MCP endpoints, not local processes. For now, export Markdown and paste it into the chat. A small HTTP bridge is on the roadmap.

### Remote assistants (HTTP)

```bash
python3 memory.py serve --http
```

It prints the URL and a token. The token is stored in `~/.agent-harness/http_token` and must be sent as `Authorization: Bearer <token>`. It binds to `127.0.0.1` only, so nothing is exposed to your network by default.

ChatGPT desktop cannot reach localhost. To use it, put a public HTTPS tunnel in front of this server (for example `cloudflared tunnel --url http://127.0.0.1:8765`), then register that HTTPS URL as a connector with the bearer token.

## Task ledger that cannot lie

Hand an agent five tasks and it may finish the easy one and call it done. This ledger fixes that: a task is marked done only when a machine check says so.

```bash
python3 tasks.py add "Client report ready" --check "test -f report.pdf" --project .
python3 tasks.py add "Call the accountant" --manual --project .
python3 tasks.py check
python3 tasks.py report
```

- `check` runs the command inside the project. Exit code 0 means pass.
- `done` refuses to change the status if the check fails.
- `--force` records `forced`, never `done`, so a pressured shortcut stays visible.
- `report` prints every task with evidence and exits non-zero while anything is unfinished.

Agents should read the table and repeat it instead of writing "all complete".

## Understand a project without dumping it

```bash
python3 project.py index --project .
python3 project.py search "build_prompt"
python3 project.py brief --project .
python3 project.py allow --project .    # let MCP tools read this folder
```

- The index stores file paths, symbols, Markdown headings, and a short summary. Never the whole content.
- `brief` prints a few hundred words: file types, entry points, key docs, recent files, unfinished tasks.
- Refresh is automatic. Every `brief` or `search` checks modification times and reparses only changed files. No scheduler, no cron, no Actions.
- Only folders added with `allow` can be read through MCP. `.env`, private keys, `node_modules`, and build output are skipped.

## Dashboard

```bash
python3 dashboard.py --out dashboard.html
```

One static file with every project's task table and the latest notes. Open it in any browser. No server, no external assets, all values escaped.

## Which local model fits this machine?

```bash
python3 local.py
```

It reads RAM and VRAM, then prints a size class and an Ollama command that fits. No download, no configuration. MoE models are mentioned separately because they load all parameters even though only a few are active per token.

## Coach: make a skill better with tests

```bash
python3 coach.py --skill skill.md --tasks tasks.json --out runs/today
```

It runs your tasks with the current skill, asks the model to rewrite the skill from its failures, then keeps the rewrite only when the validation score improves. Train and validation sets are separate, so the skill cannot just memorise the checks. Output: `skill.best.md` plus a score history.

Any agent CLI works: pass `--cmd` and use `$COACH_PROMPT` where the prompt goes.

## Arena: only claim better with numbers

```bash
python3 arena.py --skill skill.md --tasks tasks.json --out runs/arena --repeat 2
```

It compares three things on the same validation tasks: the original skill, the skill produced by this coach, and optionally a skill produced by another tool. The exit code is 0 only when the coach wins by at least `--min-gain` and does not lose to the opponent. `arena.json` keeps the numbers.

The opponent is any command that reads `COACH_TASKS` and `COACH_SKILL` and writes its result to `COACH_OUT`, so a SkillOpt adapter can be plugged in without changing this repo. No head-to-head has been run yet; the README will only claim a win after `arena.json` says so.

## Design documents with a completeness gate

```bash
python3 blueprint.py new --out docs/blueprint --name "My App"
python3 blueprint.py check --dir docs/blueprint
```

Creates fourteen skeletons: BRD, PRD, SRS, SAD, HLD, LLD, DDD, API, UIUX, TDD, TESTPLAN, DEVPLAN, RUNBOOK, DRP. Each has its required sections. `check` fails while any section is missing or still empty, so "the docs are done" becomes a machine answer, not an opinion. Wire it into the task ledger:

```bash
python3 tasks.py add "Design docs complete" --check "python3 blueprint.py check --dir docs/blueprint"
```

## Weekly news digest without paid APIs

```bash
python3 news.py --out research --days 7
```

Reads official RSS feeds listed in `news-sources.json`, deduplicates by link, keeps at most six items per source, and writes `research/YYYY-MM-DD.md`. No scraping, no paid API, no account.

The included GitHub Actions workflow runs it every Monday and commits the digest. That is the only automation that needs a cloud machine, because your laptop does not have to be on.

## Platforms

| | Linux | macOS | Windows |
|---|---|---|---|
| Tested in CI | yes | yes | yes |
| Python 3.10+ | yes | yes | yes |
| MCP stdio | yes | yes | yes |

## Everyday commands

```bash
python3 memory.py add "text" --tags a,b --project work --visibility public
python3 memory.py search "query" --project work --limit 5
python3 memory.py list --limit 20
python3 memory.py get 12
python3 memory.py stats
```

## Export

```bash
python3 memory.py export --out ./memory
```

Produces `catatan.md` and `catatan.jsonl` with public notes only.

```bash
python3 memory.py export --out ./backup --all     # local backup, do not publish
python3 memory.py import-jsonl ./memory/catatan.jsonl
```

## Privacy

- Everything stays on your machine. No telemetry.
- Notes are private unless marked `public`.
- Do not commit `memory.db`. Binary, and it may hold private notes.
- Check the export folder before you push it anywhere.

## Roadmap

- Tag filters and saved searches.
- Optional embedding search that still runs offline.
- A one-file installer for people who never open a terminal.

## Test

```bash
python3 test_memory.py
```

The same test runs on Linux, macOS, and Windows in CI.

## License

MIT.
