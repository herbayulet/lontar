# Privacy

- Everything is stored locally under `~/.agent-harness` (or `AGENT_HARNESS_HOME`).
- No telemetry, no analytics, no remote logging.
- Notes are `private` unless you mark them `public`.
- User prompts are recorded locally when a client hook is installed: first 2000 characters, at most 5000 rows, deleted oldest-first. Common secrets (API keys, tokens, passwords, bearer tokens, private-key blocks, credentials in URLs) are replaced with `[REDACTED]` before storage; this is best-effort, not a guarantee. No model, no embedding, no upload. Set `LONTAR_CAPTURE=0` to turn capture off.
- The project index stores paths, symbols, headings, and short summaries. File bodies are not copied.
- The indexer skips `.env*`, private keys, `node_modules`, build output, and anything outside an allowed folder.
- `news.py` makes outbound requests only to the RSS URLs in `src/news-sources.json`.
- Exports contain only public notes unless you pass `--all`. Check the folder before pushing it anywhere.
- `memory.db` is never committed. Add it to `.gitignore` in your own forks.
