<p align="center">
  <img src="assets/hero.svg" alt="Lontar: work that proves itself. Remember, check, prove." width="1100">
</p>

<p align="center">
  <a href="https://github.com/herbayulet/lontar/actions/workflows/test.yml"><img src="https://github.com/herbayulet/lontar/actions/workflows/test.yml/badge.svg" alt="Test status"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776ab" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/idle-23%20MB-2f6f5e" alt="About 23 MB idle">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-e0a15c" alt="License: MIT"></a>
</p>

<p align="center"><a href="README.id.md">Bahasa Indonesia</a></p>

Your assistant forgets the project between sessions. It says a task is done when
it is not. The decisions you made last week are buried in a chat log.

Lontar keeps one local record that all your assistants share: notes, a project
index, tasks tied to real commands, and the results of those commands. It runs on
your disk, in one SQLite file. No account, no daemon, no cloud model, no GPU. One
MCP process uses about 23 MB when idle.

It does not make your assistant smarter. It makes the work checkable.

## Install

macOS or Linux, Python 3.10+:

```bash
curl -fsSL https://raw.githubusercontent.com/herbayulet/lontar/main/install.sh | sh
```

Windows with Claude Desktop, one file, no Python:

[Download `lontar-windows.mcpb`](https://github.com/herbayulet/lontar/releases/latest/download/lontar-windows.mcpb)
and open it. Claude Desktop shows an install dialog and writes the MCP entry
itself. Install the same file again to update.

Windows, PowerShell, for the other clients:

```powershell
irm https://raw.githubusercontent.com/herbayulet/lontar/main/install.ps1 | iex
```

No Python? Download `lontar-windows.exe`, `lontar-macos`, or `lontar-linux`
from [Releases](https://github.com/herbayulet/lontar/releases). Those binaries are
from 0.4.1; the scripts above install current `main`. They are unsigned, so expect
a SmartScreen or Gatekeeper warning.

Then connect a client:

```bash
lontar install --opencode      # OpenCode, with the prompt hook
lontar install --claude        # Claude Desktop
lontar install --claude-code   # Claude Code, with the prompt hook
lontar install --cursor
lontar install --gemini
```

Each command backs up the client config first. Restart the client afterwards.
Details and troubleshooting: [docs/INSTALL.md](docs/INSTALL.md).

From source:

```bash
git clone https://github.com/herbayulet/lontar
cd lontar
python3 src/memory.py init
python3 src/project.py index --project .
python3 src/project.py brief --project .
python3 src/demo.py --fast
```

On Windows, use `python` instead of `python3`. The npm package is prepared but
not published yet.

## See it

```bash
python3 src/dashboard.py --serve
```

It prints `http://127.0.0.1:8766/`, opens the browser, and rebuilds the page on
every load. Every note is shown in full, with a search box. For a static file,
use `--out dashboard.html`.

<p align="center">
  <img src="assets/dashboard.png" alt="Lontar dashboard: one passed task, two open, three notes with search" width="1000">
</p>

The demo runs the whole loop in a temporary folder.

<p align="center">
  <img src="assets/demo.gif" alt="A task fails, the check runs, the task turns green, one note is saved and found" width="900">
</p>

## What you get

| Part | What it does |
|---|---|
| Shared memory | Notes in one SQLite file, searchable with FTS5, read by every MCP client |
| Project index | A short brief of the repo, so the assistant does not read 50 files first |
| Task ledger | A task becomes `done` when its check exits 0. `--force` is recorded, not hidden |
| Stale evidence | A pass is marked stale when the files change, and `report` fails until you re-run it |
| Failure traces | Every check leaves a pass/fail label with the agent, model, and skill that ran it |
| Small model (experimental) | A 16-unit network trained on those traces, to rank which skill to try next |
| Skill training (experimental) | A rewritten skill is kept only if it scores better on tasks it was not written against |
| ML promotion gate (experimental) | GEPA, DSPy, or any optimizer can propose; Lontar decides whether the proposal wins |
| Design documents (experimental) | 5, 10, or 14 documents, each with required sections. Empty sections fail the check |
| Dashboard | One local page with tasks and all your notes, searchable |
| Client reach | Claude Desktop, Claude Code, OpenCode, Cursor, Gemini CLI, Zed |

<p align="center">
  <img src="assets/architecture.svg" alt="Clients speak MCP to one local process; memory, project index, tasks, traces, claims, and the dashboard read one SQLite file" width="880">
</p>

"Experimental" means the command and its output can change, and no independent
benchmark exists. The core does not depend on it.

## What it costs

Two numbers matter every session: what gets injected, and what runs on your
machine.

- The session block is capped at 2,600 characters, about 650 tokens.
- The project brief here is 623 characters; the index it summarizes is 21,479
  characters over 83 files.
- Storing a prompt is one SQLite insert. The OpenCode plugin keeps one Python
  worker per session, so twenty prompts take 114 ms instead of 2,002 ms from
  twenty separate processes.
- A `project_search` result is 160 characters per file.
- No embedding model runs, and no model call is made to store or find a note.
- `learn.py` trains only when you invoke it. Nothing trains in the background.
- Both size claims are checked: `python3 src/claims.py --check-budget` and
  `--check-brief`.

## Why not another chat-memory tool

Chat-memory tools store what was said. Lontar stores where the project stands:
which task passed, which document is incomplete, whether a rewritten skill is
actually better. The difference matters when you need to hand work to another
agent or prove to yourself that it is finished.

| | Chat memory | Lontar |
|---|---|---|
| Stores | prompts and summaries | project state, tasks, checks, skills |
| Written | every turn, summarized | prompts with common secrets redacted, plus one note when a task ends |
| Evidence | none | exit codes, scores, `arena.json` |
| Scope | one app | every MCP client |
| "Done" | the model says so | the command exits 0 |

If all you want is a conversation log, a smaller tool is enough. Lontar is for
work that has to finish.

## Task ledger

An agent may finish the easiest of five tasks and report success. The ledger ties
each task to a command, so the status comes from the exit code.

```bash
python3 src/tasks.py add "Client report ready" --check "test -f report.pdf"
python3 src/tasks.py add "Call the accountant" --manual
python3 src/tasks.py check
python3 src/tasks.py report
```

- `check` runs each command in the project folder. Exit code 0 is a pass.
- `done` refuses to change the status when the check fails.
- `--force` marks the task `forced`, and the report shows it.
- `report` exits non-zero while anything is unfinished or stale.
- A `--manual` task cannot be machine-checked. You close it yourself.

A pass proves that a command exited 0 for the current files. It does not prove
the work is good. The pass stores a fingerprint of the project, so when files
change it becomes `stale` and the report fails until you run `check` again.

## Failure traces

Every machine check writes one row: project, task, agent, model, skill, command,
pass or fail, evidence. No model grades anything.

```bash
python3 src/traces.py stats
python3 src/traces.py list --only fail
python3 src/traces.py export --out dataset.jsonl
```

Attach the fields when you add a task:

```bash
python3 src/tasks.py add "Eval 01" --check "python3 eval/run.py --only 01" \
  --agent producer --model qwen3:8b --skill playbook
```

Secrets in the command and evidence are redacted before storage. Traces are
labels, not a training set for a chat model.

## Small model from your own traces

`src/learn.py` is the only part of Lontar that trains weights. Two layers, 16
hidden units, RMSprop, standard library only. It reads `traces` and guesses how
likely a given agent, model, and skill are to pass the next check. No GPU, no
download, no PyTorch.

```bash
python3 src/learn.py train   --project .
python3 src/learn.py eval    --project .
python3 src/learn.py predict --agent producer --model qwen3:8b --skill playbook
python3 src/traces.py stats  --model
```

Example output on a 120-trace set (synthetic, so the numbers are illustrative,
not a benchmark):

```text
$ python3 src/traces.py stats --model
120 traces, 48 pass, 72 fail
...
model: 96 train / 24 test, accuracy 0.88 vs most-common guess 0.59 (+0.28), brier 0.117
weights saved to ~/.agent-harness/learn.json

$ python3 src/learn.py predict --agent producer --model qwen3:8b --skill playbook
0.742
```

- Below 40 traces it refuses to train and Lontar keeps its old behaviour.
- It splits by time: train on older traces, test on newer ones, so the score is
  not inflated by seeing the future.
- Weights are kept only when the model beats the most-common guess. Otherwise
  the file is left alone and you are told so.
- The score ranks candidates. It is not a calibrated probability, and it never
  replaces a check.

Details and limits: [docs/LEARN.md](docs/LEARN.md).

## Skill training and ML

<p align="center">
  <img src="assets/coach-en.svg" alt="Skill training loop: run tasks, collect failures, rewrite candidates, validation gate, accept or reject, emit skill.card.md" width="900">
</p>

```bash
python3 src/coach.py --skill skill.md --tasks tasks.json --out runs/today --candidates 2
```

1. Run the training tasks with the current skill.
2. Ask a model for rewrites based on the failures.
3. Score every candidate on the training tasks and on a held-out validation set.
4. Keep a candidate only if validation improves, or ties with fewer tokens.
5. Write `skill.best.md` and `skill.card.md`.

An external optimizer can do step 2. Lontar still owns the gate:

```bash
python3 src/optimize.py --skill skill.md --tasks tasks.json \
  --cmd "python3 agent.py" --optimizer-cmd "python3 gepa_wrap.py" \
  --out runs/gepa --min-gain 0.05
```

The optimizer reads a JSON payload on stdin and prints a candidate skill. GEPA,
DSPy, or a shell script all fit. `optimize.py` exits 0 only when validation
improves by `--min-gain`; a rejected candidate stays in the output folder for
review. Lontar does not import an ML library. The one network it trains is its
own, from your traces; see above.

Compare the result with the original or another tool:

```bash
python3 src/arena.py --skill skill.best.md --tasks tasks.json \
  --out runs/arena --opponent-cmd "other-tool"
```

`arena.py` exits 0 only on a real win. No public benchmark exists yet, so this
repository makes no claim that it beats another optimizer.

## Benchmark

There is no public benchmark yet, and no claim that Lontar beats another tool.
The runner exists so a claim can be tested later:

```bash
python3 benchmarks/run.py --tasks benchmarks/example/tasks.json \
  --cmd 'python3 agent.py' --label baseline --out runs/bench --repeats 3
```

It records pass rate, tokens, and time per run, including failures. Rules for a
fair run, and what "independent" means: [benchmarks/README.md](benchmarks/README.md).

## Design documents

```bash
python3 src/blueprint.py new --out docs/blueprint --name "My App" --profile light
python3 src/blueprint.py check --dir docs/blueprint
```

Profiles: `light` (5 documents), `standard` (10), `full` (14, default). `new`
records the profile, so `check` validates only the documents you chose. A small
project does not need fourteen.

The full set runs from BRD to DRP. Every section needs one sentence of at least
40 characters; `todo`, `tbd`, and other placeholders fail the command.

## Clients

| Client | MCP tools | Prompt hook |
|---|---|---|
| OpenCode | yes | yes |
| Claude Code | yes | yes |
| Gemini CLI | yes | yes |
| Claude Desktop | yes | no |
| Cursor | yes | no |
| Zed, Codex | yes, manual entry | no |
| Claude web, ChatGPT web, Gemini web | no local access | no |

"Prompt hook" means the first prompt in a session gets a short local context, and
prompts are recorded locally with secrets redacted. Clients without it work from
the MCP instructions and call the context tool when you ask about earlier work.

Ask normally: "do you remember what we decided last time?" You do not name
tools.

## Privacy

- Everything stays in local SQLite and local files. No telemetry.
- Notes are private unless you mark them `public`.
- MCP reads only folders you added with `project.py allow`. Symlinks are skipped.
- The indexer skips `.env` files, private keys, `node_modules`, build output, and
  agent config folders.
- Prompt, note, and trace text is redacted for common secrets before storage. A
  task's check command is stored as written because it has to run again.
  Redaction is best effort; turn capture off with `LONTAR_CAPTURE=0`.
- A schema upgrade copies `memory.db` to a timestamped `.bak-` file before it
  changes anything.
- Do not commit `memory.db`.

## Limits

- A passing check is evidence, not proof of quality.
- Fingerprints use path, size, and mtime. A change that keeps both can pass
  unnoticed.
- Prompt injection through repository text is not fully solved.
- Windows and macOS installers have CI coverage but no physical test yet.
- The coach and arena have no independent benchmark.

## Tests

```bash
for t in tests/test_*.py; do python3 "$t" || break; done
node integrations/opencode/plugin.test.mjs
```

The same suite runs on Linux, macOS, and Windows, Python 3.10 and 3.12. What is
tested, measured, and still open: [docs/QA.md](docs/QA.md).

Nine claims about this repository have a command behind them:
`python3 src/claims.py` runs all of them and exits 0 only while they hold. The
list is in [docs/CLAIMS.md](docs/CLAIMS.md). Nothing here asks you to take the
README on trust — run it and judge.

## Status

Early. The core is memory, project index, tasks, traces, dashboard, and the
claims check; those are tested on Linux, macOS, and Windows. Coach, arena,
optimize, blueprint, and news are experimental and marked as such in the CLI.
The arena has not been run against another skill optimizer, so no comparative
claim is made. Who it is ready for today, and what blocks a wider release:
[docs/READINESS.md](docs/READINESS.md). What each version must prove before the
next: [docs/ROADMAP.md](docs/ROADMAP.md). Treat it as a tool for people who want
their AI work checked, not as a finished platform.

## License

MIT.
