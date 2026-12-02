# Positioning

Lontar is the local control plane that keeps an AI assistant's work honest.

One sentence, for a README or a pinned post:

> Lontar keeps your project's context on your machine and refuses to call work
> done until a check passes.

## The three worries it answers

1. **The assistant forgot.** A new session starts blank: no decisions, no
   constraints, no idea what broke last time. Lontar keeps one short record per
   project, written when work ends, not on every turn.
2. **"Done" was a claim, not a fact.** An agent says five tasks are complete and
   only the easy one is. Lontar ties a task to a command; the status stays red
   while the command fails, and a forced shortcut stays visible.
3. **The work lives in someone else's cloud.** Notes, plans, and checks sit in a
   SQLite file on your disk. No account, no sync, no telemetry. You can read it,
   export it, or delete it without asking.

## Who it is for

- **Solo builders and vibe coders.** You move between sessions and tools all day.
  Lontar carries the project with you and shows what still blocks the finish.
- **Non-developers on Windows.** You drive an assistant without wanting a
  terminal. The dashboard shows what is stored, what changed, what is checked,
  and what to do next. A check you cannot see is a check you cannot trust.
- **Developers and small teams.** You need an auditable local state, checks that
  can be rerun, and no config changed behind your back.

## What it is not

- Not a chat-memory product. It stores project state, not transcripts.
- Not a model, an agent, or a chat client.
- Not a cloud service. There is no hosted account to cancel.
- Not a promise that the work is good. It proves that a specific check passed
  for a specific revision. Taste, design, and deployment still need a human.

## Principles

- **Local-first.** Everything under `~/.agent-harness`, or the folder you point
  at. Network calls only for the RSS feeds you list.
- **Evidence over claims.** Exit codes, scores, and timestamps. No score without
  a command behind it.
- **No silent writes.** The agent writes a note when work ends, one line, marked
  private by default.
- **Portable and reversible.** Export and delete are part of the product, not a
  support ticket.

## How it works

1. `project.py index` reads the repo once and builds a short brief.
2. `tasks.py add ... --check "npm test"` ties a task to a command.
3. `tasks.py report` stays red until every check passes. The dashboard shows
  which one, with the output.

## Honest limits

A passing check means the command exited 0 on that revision, with that input.
It does not mean the result is correct, safe, or well designed. Lontar marks a
check stale when the input changes; it never upgrades a machine pass into a
human approval.

## Status

Early. The pieces work and are tested; the integrated onboarding, the Windows
installer, and public benchmarks are not done yet. Claims will be added only
when they can be reproduced.
