# Install

Lontar is local: no account, no cloud. Pick one path.

| You are | Windows | macOS / Linux |
|---|---|---|
| Claude Desktop only, no Python | download `lontar-windows.mcpb`, open it | install normally, then `lontar install --claude` |
| Have Python 3.10+ | `irm .../install.ps1 \| iex` | `curl .../install.sh \| sh` |
| No Python, no Node | download `lontar-windows.exe` from Releases | download `lontar-macos` or `lontar-linux` |
| Have Node (optional) | `npx lontar install --opencode` | same |

All data lives in `~/.agent-harness` (Windows: `%USERPROFILE%\.agent-harness`).

## Ask your AI to install it

If your assistant can run commands on your machine (OpenCode, Claude Code,
Cursor, a terminal agent), you can say:

> Install Lontar from https://github.com/herbayulet/lontar
> and connect it to OpenCode.

The repository ships [AGENTS.md](../AGENTS.md) with exact steps: OS detection,
fallback order, verification, and what not to touch. The agent still needs you to
restart the client before the new tools appear.

Web chat cannot do this: ChatGPT, Claude web, and Gemini web have no access to
your filesystem. For those, install locally first, then the desktop app or CLI
agent can use it.

## Optional: npm

The package is prepared but not published yet. When it is available:

```bash
npx lontar install --opencode     # OpenCode: MCP entry + hook plugin
npx lontar install --claude       # Claude Desktop: MCP entry
```

Node is only a launcher; the server is Python. Restart the client afterwards.

## Windows, Claude Desktop, one file

Download [`lontar-windows.mcpb`](https://github.com/herbayulet/lontar/releases/latest/download/lontar-windows.mcpb)
and open it. Claude Desktop shows an extension install dialog, adds the MCP
server, and asks you to restart. The bundle contains `lontar-windows.exe`, so
Python is not needed.

If double-click does nothing, open Claude Desktop → Settings → Extensions →
Advanced → Install extension and pick the file.

To update, install the newer `.mcpb`. The database in
`%USERPROFILE%\.agent-harness` is untouched. Notes and tasks are shared with
every other client.

## Windows without Node

PowerShell:

```powershell
irm https://raw.githubusercontent.com/herbayulet/lontar/main/install.ps1 | iex
```

Options:

```powershell
.\install.ps1 -Client claude -AddPath
.\install.ps1 -Local .              # from a cloned repo
```

Installs to `%LOCALAPPDATA%\Lontar`, creates `lontar.cmd`, and optionally adds it
to the user PATH. Requires Python 3.10+.

## macOS and Linux without Node

```bash
curl -fsSL https://raw.githubusercontent.com/herbayulet/lontar/main/install.sh | sh
```

Options:

```bash
sh install.sh --client claude
sh install.sh --local . --dest ~/.local/share/lontar
```

Installs to `~/.local/share/lontar` and writes `~/.local/bin/lontar`. Add that
folder to PATH if the script tells you to.

## Binary, no Python

Download from [Releases](https://github.com/herbayulet/lontar/releases):

- `lontar-windows.exe`
- `lontar-macos` (Apple Silicon / Intel build as provided by the runner)
- `lontar-linux`

Then:

```bash
./lontar-linux install --claude
./lontar-macos install --claude
lontar-windows.exe install --claude
```

Binary mode installs the MCP server only. The hook plugin (auto context and
prompt capture) needs the Python source, so it is skipped.

Unsigned builds: Windows SmartScreen and macOS Gatekeeper will warn. On macOS,
right-click → Open once, or `xattr -d com.apple.quarantine ./lontar-macos`.
There is no code signing certificate yet.

## Claude Desktop: Chat tab vs Code tab

The two tabs do not read the same configuration:

| Tab | Config | Command |
|---|---|---|
| Chat | `claude_desktop_config.json` | `lontar install --claude` |
| Code | Claude Code config (`~/.claude.json` + hooks) | `lontar install --claude-code` |

Install both if you want Lontar in both tabs:

```bash
lontar install --claude
lontar install --claude-code
```

Both tabs share one database, so notes from one appear in the other. Only the
Code tab gets the prompt hook; the Chat tab relies on the MCP instructions, so
the assistant calls the context tool itself when you ask about earlier work.

You never need to name a tool. Ask normally: "do you remember what we decided
last time?" and the assistant should look it up.

## Claude Code, Cursor, Gemini CLI

One command each (config backed up first):

```bash
lontar install --claude-code     # ~/.claude.json
lontar install --cursor          # ~/.cursor/mcp.json
lontar install --gemini          # ~/.gemini/settings.json
```

These clients get the MCP tools. Claude Code and Gemini CLI also get the prompt
hook: one local context injection on the first turn and local prompt capture.
Cursor has no stable prompt hook yet, so it gets MCP tools only.

## Zed, Codex, other stdio clients

Add the server manually:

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

The exact key name differs per client. Codex uses TOML in `~/.codex/config.toml`;
Zed uses `context_servers` in its settings JSON.

## Where the data lives

- Database: `~/.agent-harness/memory.db` (mode 600, folder 700).
- Project indexes: `~/.agent-harness/projects/<slug>/index.db`.
- Allowed folders: `~/.agent-harness/allow.txt`. A project must be allowed
  before MCP tools can read it:

```bash
lontar project index --project /path/to/project
lontar project allow --project /path/to/project
```

Set `AGENT_HARNESS_HOME` to move all of it.

## Prompt capture

On by default with the OpenCode plugin. Stored locally: first 2000 characters
per prompt, at most 5000 rows, oldest pruned first. No model call, no embedding,
no upload. Turn it off with `LONTAR_CAPTURE=0`.

## Uninstall

```bash
npx lontar uninstall     # or: lontar uninstall
```

Removes the MCP entry and hook plugin. Your data stays until you delete
`~/.agent-harness` yourself.

## Troubleshooting

- `Python 3.10+ not found` — install Python, or use the binary release.
- MCP server does not start — run the configured command by hand and read the
  error.
- Hooks do nothing — the client hook API may have changed. MCP tools keep
  working; look for `[lontar]` in the client log.
- `not allowed yet` — run `project allow` for that folder.
- macOS says the binary is damaged — remove the quarantine flag, or use npm.
