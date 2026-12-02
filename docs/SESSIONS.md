# What Lontar knows about the session

Every MCP client sends its name and version when it connects. Lontar stores that,
plus the working directory of the server process and a timestamp.

The `memory_context` tool returns:

```
client: Claude Desktop 1.4
cwd: /home/you/projects/app
session started: 2026-12-03T10:00:00Z

last notes:
#12 Publish on Tuesdays
#11 Ray wants the house
```

So an assistant can answer "which app am I in" and "which folder am I looking at"
without guessing.

## Limits, stated plainly

| What you asked for | Status |
|---|---|
| Which client is connected | Yes, from the MCP handshake |
| Which project folder | Only as reliable as the server's working directory. Tools that take a `project` argument are exact |
| Notes shared across clients | Yes, one database |
| Recall a previous chat automatically | Partly: OpenCode and Claude Code keep local transcripts, and `memory_context` appends the last readable one |
| Read Claude Desktop chat history | No. It lives in the app's internal store with no supported API |
| Read ChatGPT or Gemini web history | No. Server side, not accessible |
| Read local CLI transcripts | Yes: Claude Code JSONL and the OpenCode SQLite database |

## Why automatic recall is not built in

Reading another app's private store is brittle: it breaks on updates, can capture
things you did not mean to keep, and may violate the app's terms. The alternative
is explicit and survives updates: one short note at the end of a task.

If transcript import is added later, it will be a separate command, off by default,
with a clear list of what it reads.
