# Benchmark

A benchmark is only useful if someone else can run it and get the same numbers.
This folder holds the runner, an example task set, and the rules.

## What it measures

Pass rate, tokens, and seconds on a fixed set of tasks with deterministic
checkers. No model grades another model.

## Rules

1. Write the claim before running: "skill X raises pass rate on the test set at
   the same model and harness".
2. Keep `test` separate from `tasks` and `validation`. The optimizer must never
   see `test`.
3. Run every condition with the same model, harness, machine, and temperature.
4. Run at least three times per condition. Report the spread, not one lucky run.
5. Publish the raw JSON, including failures, and the exact commands.
6. If the result is inconclusive, say so.
7. Do not edit the test set after seeing the score.

## Run

```bash
python3 benchmarks/run.py --tasks benchmarks/example/tasks.json \
  --cmd 'python3 agent.py' --label baseline --out runs/bench --repeats 3

python3 benchmarks/run.py --tasks benchmarks/example/tasks.json \
  --cmd 'python3 agent.py' --skill skill.best.md \
  --label candidate --out runs/bench --repeats 3
```

Each label writes `runs/bench/<label>.json`. Compare `summary.score`,
`summary.tokens`, and the `runs[].failures` list.

## Independence

Running this yourself makes the result reproducible, not independent. Independence
means someone else runs the same command and gets the same numbers. Send the repo
and the command to a reviewer, and ask them to pick tasks you have not seen.
