# Privacy

- Everything is stored locally under `~/.agent-harness` (or `AGENT_HARNESS_HOME`).
- No telemetry, no analytics, no remote logging.
- Notes are `private` unless you mark them `public`.
- The project index stores paths, symbols, headings, and short summaries. File bodies are not copied.
- The indexer skips `.env*`, private keys, `node_modules`, build output, and anything outside an allowed folder.
- `news.py` makes outbound requests only to the RSS URLs in `src/news-sources.json`.
- Exports contain only public notes unless you pass `--all`. Check the folder before pushing it anywhere.
- `memory.db` is never committed. Add it to `.gitignore` in your own forks.
