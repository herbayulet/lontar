# Design

Lontar is a local control plane, not a model and not a chat client.

## Layers

1. **Storage.** One SQLite file for notes with FTS5. One SQLite file per project for the index. JSON for tasks.
2. **Tools.** Small Python modules: memory, project, tasks, dashboard, blueprint, coach, arena, learn, news, local, setup.
3. **Transport.** MCP over stdio for desktop clients, MCP over HTTP with a bearer token for remote ones.
4. **Entry point.** `src/lontar.py` dispatches every subcommand and is what the one-file build wraps.

## Boundaries

- No network calls except the RSS feeds you list and the Ollama status check.
- No background daemon. The index refreshes when a tool asks for it and files changed.
- Prompt capture is one append per turn: truncated to 2000 characters, common
  secrets redacted, no model call, no embedding, capped at 5000 rows. Notes are
  still written on demand, by the agent, in one line each.
- No hidden state: everything lives under `~/.agent-harness` or the folder you point at.

## Why checks and scores

A model can claim success. A check cannot. Every claim in this project should be
reproducible by a command that exits 0 or 1, and every comparison by `arena.json`.
Each pass stores a fingerprint of the project; after files change, the pass is
`stale` and `report` fails until the check runs again.
