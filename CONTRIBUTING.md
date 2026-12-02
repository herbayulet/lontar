# Contributing

## Before you send a patch

```bash
for t in tests/test_*.py; do python3 "$t" || break; done
```

All tests must pass on your machine. CI runs the same suite on Linux, macOS, and Windows.

## Rules

- Standard library only. A new dependency needs a very good reason.
- Keep user-facing CLI text in English. Docs are English and Indonesian.
- No secrets, tokens, or personal paths in code, tests, or fixtures.
- One change per pull request, with a test that fails before the change.
- Do not claim a comparison with another tool unless `arena.json` shows it.

## Structure

```
src/      modules and the lontar.py entry point
tests/    one test file per module
assets/   diagrams and the demo recording
examples/ sample inputs
docs/     design and privacy notes
```
