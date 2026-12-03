# Lontar

A local control plane for AI-assisted work: project memory, a task ledger that
cannot go green on a failed check, and checks you can rerun. Python 3.10+,
SQLite, no cloud, no account, no daemon.

This file is for an AI agent asked to install or inspect Lontar. Follow it
instead of guessing.

## If the user asks you to install Lontar

1. Check what is available: `python3 --version` (Windows: `python --version` or
   `py -3 --version`), `node --version`, and `npm view lontar version`.
2. With Python 3.10+, use the script for the OS:
   - macOS/Linux: `curl -fsSL https://raw.githubusercontent.com/herbayulet/lontar/main/install.sh | sh`
   - Windows: `irm https://raw.githubusercontent.com/herbayulet/lontar/main/install.ps1 | iex`
3. Without Python, download a binary from
   https://github.com/herbayulet/lontar/releases and run
   `lontar-<os> install --claude` or `install --opencode`.
4. npm is optional and may not be published. Use it only when
   `npm view lontar version` succeeds:
   ```bash
   npx lontar install --opencode     # OpenCode
   npx lontar install --claude       # Claude Desktop
   ```

Other clients have their own flag after any install path:
`lontar install --claude-code`, `--cursor`, `--gemini`. Claude Code and Gemini CLI
also get a prompt hook; Cursor gets MCP tools only.

Never use `sudo`. Never write outside the user's home directory. The installer
backs up any client config before editing it.

## Verify

```bash
lontar install --check       # exit 0 when at least one client is configured
lontar --help
```

MCP server smoke test (reads one JSON-RPC line, should answer with
`lontar-memory`):

```bash
printf '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\n' | lontar serve
```

A client restart is required before new MCP tools appear. You cannot restart the
client for the user; ask them to do it.

## After install

- Index the user's project:
  ```bash
  lontar project index --project /path/to/project
  lontar project allow --project /path/to/project
  ```
- `project allow` is required before MCP project tools can read a folder.
- Notes live in `~/.agent-harness/memory.db` (mode 600). Do not copy it into a
  repository, paste its contents into chat, or commit it.

## Boundaries

- Do not read, print, or upload `.env`, tokens, private keys, or the database.
- Prompt capture is on by default with the OpenCode hook: first 2000 characters
  per prompt, local only, `LONTAR_CAPTURE=0` disables it.
- Binary installs do not include the hook plugin; MCP tools only.
- Web chat (ChatGPT, Claude web, Gemini web) cannot run a local install. Only
  agents with local shell access can.
- Do not claim a check proves the work is correct. It proves a command exited 0
  for a revision.
