# Who it is for today

Lontar works today for one person on their own machine. It is usable by a
technical friend who is willing to read the install steps. It is not yet ready
for a general audience, and the reasons are specific.

## 1. You, on your own machine

Ready. Verified on Linux, and by CI on Windows and macOS:

- `install.sh` / `install.ps1` installs the current source, Python standard
  library only.
- Memory, project index, tasks, traces, dashboard, and the claims page work.
- Prompt capture is local and redacted; `LONTAR_CAPTURE=0` turns it off.
- A schema upgrade backs up `memory.db` first.

Watch: the dashboard `--serve` has no auth and binds to localhost. A pass proves
a command exited 0, not that the work is good.

## 2. A technical friend

Usable, with these caveats:

- The install scripts follow `main`, so they get unreleased code. Pin a tag with
  `LONTAR_VERSION=v0.3.0` if that matters.
- Binary downloads on the releases page are still `0.3.0`, older than `main`.
  No binary contains the 0.4.0 work yet.
- Binaries are unsigned. Windows SmartScreen and macOS Gatekeeper will warn.
- npm is not published (`npm view lontar` returns 404).
- No support promise. Issues are welcome, answers are best effort.

## 3. General public

Not yet. These are the real blockers, in order:

| Blocker | Why it stops a normal user | Effort |
|---|---|---|
| npm not published | Most expected install path is missing | Needs `npm login` and 2FA |
| 0.4.0 not released | Binary is older than the docs | Tag, rebuild, upload |
| Unsigned binaries | Security warnings look like malware | Certificate or notarization |
| No upgrade path in the app | Users must rerun the installer | Small, needs testing per client |
| No independent benchmark | "Is it better?" has no number yet | Run `benchmarks/run.py` with a real model |
| No client screenshots | Hook setup is hard to follow | One screenshot per client |
| No security policy | Reports have no private channel | `SECURITY.md` |

## What is already fine for strangers

- MIT license.
- No account, no telemetry, no server, no GPU.
- Secrets are redacted before storage, best effort.
- The index skips `.env`, private keys, symlinks, and build output.
- Nine README claims have commands that prove them.
- Experimental modules say so when you run them.

The gap is distribution and proof, not the core.
