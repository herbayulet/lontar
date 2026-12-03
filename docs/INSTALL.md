# Install

Lontar runs on Python 3.10+ and talks to assistants over MCP. There is no
account and no cloud. The npm package is a small launcher; the product is Python.

## OpenCode

```bash
npx lontar install --opencode
```

This writes one MCP entry and one hook plugin into `~/.config/opencode`:

- `opencode.jsonc` gets a `lontar` server, comments preserved, old file backed up.
- `plugins/lontar/` gets the hook: session context injection and prompt capture.

Restart OpenCode. In the next session, the assistant receives a short `<lontar>`
block and each prompt is appended to the local database.

If OpenCode is installed elsewhere, point the installer at its config folder:

```bash
npx lontar install --opencode --dir /path/to/opencode-config
```

Uninstall:

```bash
npx lontar uninstall
```

## Claude Desktop

```bash
npx lontar install --claude
```

Then restart Claude Desktop. The config file is backed up before it is changed.

## Without npm

```bash
git clone https://github.com/herbayulet/lontar
cd lontar
python3 src/install.py --opencode     # or --claude
```

## Claude Code, Cursor, Zed

Add the stdio server manually:

```json
{
  "mcp": {
    "lontar": {
      "type": "local",
      "command": ["python3", "/absolute/path/to/lontar/src/memory.py", "serve"]
    }
  }
}
```

The exact key name differs per client. The command is always the same.

## Where the data lives

- Database: `~/.agent-harness/memory.db` (mode 600, folder 700).
- Project indexes: `~/.agent-harness/projects/<slug>/index.db`.
- Allowed folders: `~/.agent-harness/allow.txt` — a project must be allowed
  before MCP tools can read it:

```bash
python3 src/project.py index --project /path/to/project
python3 src/project.py allow --project /path/to/project
```

Set `AGENT_HARNESS_HOME` to move all of it somewhere else.

## Prompt capture

On by default when the OpenCode plugin is installed. Stored locally: the first
2000 characters of each user prompt, at most 5000 rows, oldest pruned first. No
model call, no embedding, no upload.

Turn it off:

```bash
export LONTAR_CAPTURE=0
```

## Uninstall

```bash
npx lontar uninstall     # removes the MCP entry and the hook plugin
```

Your data stays in `~/.agent-harness`. Delete that folder yourself if you want a
clean slate. This is deliberate: an uninstall should not destroy notes by
surprise.

## Troubleshooting

- `lontar: Python 3.10+ not found` — install Python and make sure `python3` (or
  `python` on Windows) is on PATH, or set `LONTAR_PYTHON`.
- MCP server does not start — run the command from the config by hand and read
  the error: `python3 ~/.agent-harness/.../memory.py serve` (path depends on how
  it was installed).
- Hooks do nothing — the hook API may have changed. MCP tools keep working even
  if the hook fails; check the OpenCode log for `[lontar]`.
- Project tools say `not allowed yet` — run `project.py allow` for that folder.
