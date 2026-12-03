# Claims

Every claim in the README that a machine can check has a command here. Run them
all with `python3 src/claims.py`. Exit code 0 means all nine still hold; a failing
one prints which claim broke.

| Klaim | Perintah |
|---|---|
| The core uses only the Python standard library. | `python3 src/claims.py --check-stdlib` |
| Memory, tasks, traces, and the dashboard never open a network connection. | `python3 src/claims.py --check-network` |
| Notes live in one SQLite file. | `python3 src/claims.py --check-sqlite` |
| A failing check cannot mark a task done. | `python3 tests/test_tasks.py` |
| A pass goes stale when the project files change. | `python3 tests/test_tasks.py` |
| Common secrets are redacted before they are stored. | `python3 tests/test_security.py` |
| MCP clients get protocol negotiation and readable tool errors. | `python3 tests/test_mcp.py` |
| The context injected at session start stays under 700 tokens. | `python3 src/claims.py --check-budget` |
| A project brief is much smaller than the files it summarizes. | `python3 src/claims.py --check-brief` |

## What "proven" means here

- Standard library: top-level imports in `src/*.py` are stdlib or local modules.
  An import inside a function is an optional feature (for example `openpyxl` to
  read `.xlsx` headings) and is not required to run.
- No network: `urllib` and `socket` appear only in `news.py` and `setup.py`, which
  run when you invoke them. `memory.py` and `dashboard.py` run an HTTP server on
  localhost; that is incoming, not outgoing.
- One file: after a note is written, the text is read back by opening
  `memory.db` directly with `sqlite3`, with no Lontar code in between.

Two claims are about cost, not correctness:

- Context budget: with 300 stored notes, the session block stays under 2,600
  characters, about 650 tokens at 4 characters per token. That is the ceiling,
  not the usual size.
- Brief: 40 files of roughly 2,000 characters each produce a brief under a tenth
  of that text and under 2,000 characters. The brief lists structure, not
  content, so it cannot replace reading a file you actually need.

Each command is a test of its claim, not a review of it. A green run says the
checked behavior still happens on this machine and Python version.
