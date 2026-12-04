# Versioning

Lontar uses semantic versioning with one rule added: a version number exists only
when a tag exists. A number in `package.json` without a tag is not a release.

## Why the first release was 0.1.0

`0.1.0` is the first public cut. `0.1.1` would mean a bug fix to an already
released `0.1.0`, and no such release existed before it.

## Why the history shows 0.1.0 then 0.3.0

The npm package was added with `"version": "0.2.0"` in `ef721af`. Later the same
day, `60abcc4` bumped it to `0.3.0` before any tag or artifact was published.
The result: no `v0.2.0` tag, and the release list looks like a jump.

The code did not skip a release. The label did. `v0.2.0` was never downloadable,
never tagged, and has no release entry. It is recorded in `CHANGELOG.md` so the
gap is explainable.

## Rules from 0.4.0 onward

1. A release is a git tag plus a changelog section in the same commit as the
   version bump.
2. New behavior: bump the minor version (`0.4.0` → `0.5.0`). Fixes only: bump
   the patch (`0.4.0` → `0.4.1`). Breaking change before 1.0: bump the minor.
3. `package.json`, `SERVER_VERSION`, `packaging/mcpb/manifest.json`, and the top
   `##` heading in `CHANGELOG.md` must match. `tests/test_mcp.py` and
   `tests/test_mcpb.py` fail if they do not.
4. Never rebuild or move a published tag. If a release is wrong, publish the next
   patch.
5. No retroactive tags for versions that were never released. Document the gap
   instead.

## Current map

| Version | Tag | State |
|---|---|---|
| 0.1.0 | `v0.1.0` | tagged |
| 0.2.0 | none | label only, never released |
| 0.3.0 | `v0.3.0` | tagged, binaries on the release page |
| 0.4.0 | `v0.4.0` | tagged, binaries on the release page |
| 0.4.1 | `v0.4.1` | tagged, binaries and Windows `.mcpb` on the release page |
