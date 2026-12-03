# What Lontar knows about the session

Every MCP client sends its name and version when it connects. Lontar stores that,
plus the working directory of the server process and a timestamp.

The `session_context` tool (previously `memory_context`) returns:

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
| Recall a previous chat automatically | Partly: OpenCode and Claude Code keep local transcripts; the hook appends the last readable one, and `session_context` returns it on demand |
| Read Claude Desktop chat history | No. It lives in the app's internal store with no supported API |
| Read ChatGPT or Gemini web history | No. Server side, not accessible |
| Read local CLI transcripts | Yes: Claude Code JSONL and the OpenCode SQLite database |
| Record the current prompt | Yes, when the plugin is installed: one append. `LONTAR_CAPTURE=0` turns it off |

## What runs automatically

With the OpenCode plugin installed, two things happen without a daemon:

1. At session start, one short `<lontar-context>` block is added: project brief,
   last few notes, and the tail of the last readable chat. Project text is wrapped
   in `<untrusted-data>` and marked as data, not instructions.
2. On each prompt, the text is appended to `prompts` in `memory.db`: first 2000
   characters, duplicate lines skipped, oldest rows pruned after 5000.

Both are one local process call and one insert. The transcript reader takes the
last 256 KB of a file, not the whole file. If the hook fails, the client keeps
working without memory.

## Why it does not read every app

Reading another app's private store is brittle: it breaks on updates, can capture
things you did not mean to keep, and may violate the app's terms. Lontar reads
only what the client writes to disk in a documented location. Everything else is
an explicit note.
