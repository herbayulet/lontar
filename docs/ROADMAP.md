# Roadmap to 1.0

This is a hypothesis, not a promise. Each release has an exit gate. The data from
that gate decides the next scope, and a feature can be cut if the evidence does
not justify it.

Numbers are version labels, not dates.

## 0.4 — safety and correctness

Ship what is already on `main`: stale evidence, traces, schema migration with
backup, injection boundary, MCP compliance, redaction, worker, claims page.

Exit gate:

- `v0.4.0` tagged, three binaries built by CI.
- `main` green on Linux, Windows, macOS.
- Nine claims pass from a clean checkout.

## 0.5 — learning loop

Trajectory capture, a versioned skill registry, SkillOpt or GEPA as the proposer,
and the existing held-out gate as the only path to promotion.

Exit gate:

- Benchmark results stored per task, per run, with tokens, seconds, and
  trajectory path.
- A candidate skill is promoted only on a strict held-out improvement.
- The previous skill can be restored with one command.
- No previously passing task regresses without being listed.

## 0.6 — analysis, not more features

The release that reads the 0.5 data and says what to fix. New surface is a report,
not a new subsystem.

Analysis runs at this gate:

- failure clusters: wrong tool, wrong format, missing file, timeout, check error;
- regressions between versions;
- check flakiness across repeated runs;
- token and time cost per passing task;
- train/validation/test gap, to catch overfitting;
- which accepted edits correlate with gains.

Exit gate:

- `lontar analyze` rebuilds the report from raw run files, with no hand editing.
- Every failing task has a named cause or is marked unknown.
- A prioritized list exists: P0 false pass, P1 regression, P2 cost and speed.

## 0.7 — reliability at real size

What breaks when the project is not a demo.

- 10k notes, 2k indexed files, 10 concurrent clients.
- Windows file locks, crash during migration, interrupted check.
- Upgrade and downgrade between adjacent versions.
- Index of a monorepo without reading ignored folders.

Exit gate:

- Soak test and concurrency test pass on all three operating systems.
- A failed migration restores the backup automatically.
- No unbounded growth in database, handles, or memory.

## 0.8 — distribution

The release that makes install boring.

- npm published, binaries signed or notarized.
- One upgrade command that keeps data and settings.
- Uninstall that removes hooks and config entries.
- Screenshots per client, and a troubleshooting page with real error messages.

Exit gate:

- Install and uninstall succeed on clean Linux, Windows, and macOS machines.
- A non-technical person reaches the dashboard without reading source.

## 0.9 — security review

- Threat model written down, including what Lontar does not protect against.
- Injection tests against project text, notes, and transcripts.
- Redaction tested against encoded secrets and report the known misses.
- MCP revision 2026-07-28 support, or a written reason not to.
- Independent review of the task gate: can anything mark a task done without a
  passing check.

Exit gate:

- Findings are fixed or listed as accepted risk with a reason.

## 1.0 — stable contracts

1.0 means the interfaces stop moving, not that the model got smarter.

- MCP tool names and input schemas are frozen.
- CLI commands and exit codes are documented and stable.
- Database schema has a documented migration and rollback path.
- Deprecation policy: one minor version of warning before removal.
- Benchmark published with raw data, including failures and a third-party rerun.

Exit gate:

- Three consecutive minor releases with no breaking change.
- A rerun by someone outside the project reproduces the benchmark within a stated
  range.

## Rules that hold across every version

1. A release is a tag plus a changelog section plus artifacts. No label-only
   versions.
2. No claim without a command or a raw result file.
3. The core stays Python standard library. Learning and training are external
   processes.
4. A pass proves a command exited 0. It never proves quality.
5. If a gate fails, the version waits. Shipping on time is not a goal.
