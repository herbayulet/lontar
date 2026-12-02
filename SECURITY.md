# Security

## Reporting

Do not open a public issue for a vulnerability. Use GitHub's private vulnerability
reporting on this repository, or email the maintainer listed on the profile.

Include what you can: affected version, steps to reproduce, impact, and any proof.

## Scope

Lontar runs locally and reads local folders. Things worth reporting:

- path traversal in project indexing or file access,
- the HTTP server accepting requests without a valid bearer token,
- command injection through task checks or coach commands,
- the indexer reading `.env`, private keys, or files outside allowed folders,
- secrets written to the database or to exports.

## What is not a vulnerability

- Running untrusted code you asked Lontar to run.
- Local files being readable by your own user account.
