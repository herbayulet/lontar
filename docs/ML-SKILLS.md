# ML skills from GitHub

Lontar does not train model weights. It is a place to attach external ML tools
and judge their output with checks. This page lists what is worth attaching, what
is not, and how to wire it without bloating the core.

All star counts and licenses are a snapshot from 3 December 2026.

## Three ways to use an ML repo

1. **As a skill (cheapest).** A Markdown skill tells the agent when to call the
   tool. Lontar records the outcome through `tasks.py` and `traces.py`.
2. **As an optimizer (useful).** An external prompt/skill optimizer proposes a
   rewrite; Lontar's coach validates it on held-out tasks and only then promotes.
3. **As a trained model (heavy).** Training stays outside Lontar. Lontar exports
   labeled traces; the user trains with their own GPU stack.

The core stays Python standard library. Every ML dependency is optional and
installed by the user.

## Shortlist

| Domain | Repo | Stars | License | Fit for Lontar |
|---|---|---:|---|---|
| Prompt/skill optimization | [gepa-ai/gepa](https://github.com/gepa-ai/gepa) | 7.7k | MIT | **Best fit.** Reflective optimizer; use it to propose, Lontar to validate |
| Prompt optimization | [stanfordnlp/dspy](https://github.com/stanfordnlp/dspy) | large | MIT | Mature, heavier; same propose/validate pattern |
| Research automation | [microsoft/RD-Agent](https://github.com/microsoft/RD-Agent) | 15.6k | MIT | Runs R&D experiments; attach as a skill with deterministic checks |
| Research experiments | [Xiangyue-Zhang/auto-deep-researcher-24x7](https://github.com/Xiangyue-Zhang/auto-deep-researcher-24x7) | 1.1k | Apache-2.0 | Runs long experiments; useful if you have GPU |
| Stateful agents | [letta-ai/letta](https://github.com/letta-ai/letta) | 25.6k | Apache-2.0 | Overlaps Lontar memory; not worth duplicating |
| Self-improving infrastructure | [Human-Agent-Society/reef](https://github.com/Human-Agent-Society/reef) | 7.6k | Apache-2.0 | Experimental; watch, do not depend on it |

Avoid for redistribution or defaults:

- `PrimeIntellect-ai/prime-agent`: license reported as `NOASSERTION`.
- `NousResearch/hermes-agent-self-evolution`: no license file in the snapshot.
- Any repo without a clear license. Running it locally is your call; shipping it
  inside Lontar is not.

## What actually makes it "self-learning"

An optimizer alone does not learn your project. The loop needs a label:

```
task → agent or ML tool → check exits 0/1 → trace
     → optimizer proposes a new skill
     → validation on held-out tasks
     → promote only on a real gain, else rollback
```

Lontar already supplies the label (`tasks.py`), the trace (`traces.py`), and the
comparison (`arena.py`). GEPA or DSPy can sit in the "propose" step. Without the
label, you get a tool that sounds smarter, not one that is measured.

## Wiring order that works

1. Write a task with a deterministic check (file exists, test passes, JSON key
   matches). Avoid "the model says it is good".
2. Record `--agent`, `--model`, `--skill` so traces can be grouped.
3. Run the external tool as a skill or as `--opponent-cmd` in the arena.
4. Keep a held-out set the optimizer never sees.
5. Promote only when validation improves; keep the old skill for rollback.

`src/optimize.py` is that gate. The optimizer reads a JSON payload on stdin and
prints a candidate skill:

```bash
python3 src/optimize.py --skill skill.md --tasks bench.json \
  --cmd "python3 agent.py" --optimizer-cmd "python3 gepa_wrap.py" \
  --out runs/gepa --min-gain 0.05
```

Exit code 0 means the candidate was promoted. A rejected candidate stays in the
output folder, with `result.json` showing both scores.

## Warnings

- **Supply chain**: these are large third-party codebases. Pin versions, review
  install scripts, and do not run them with credentials they do not need.
- **GPU and cost**: some ML tools want VRAM. Lontar itself stays at about 23 MB
  idle; the ML tool pays its own bill.
- **Contamination**: if the optimizer sees the test set, the score is worthless.
  Keep train, validation, and test separate.