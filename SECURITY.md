# Security policy

Private AI Lab is meant to stop personal data from leaving a company. A way to make it leak is a security issue, even when it
looks like an ordinary detection miss.

## What to report privately

- A way to get personal data, a secret or a client term past the gateway to the frontier model (encoding, splitting, look-alike
  characters, prompt tricks, anything).
- A way to change or delete audit log entries without `verify_audit` noticing.
- A way around client keys, rate limits, the frontier quota or the trusted-proxy check.
- Anything that makes the gateway send a request out when a detection layer failed (it must fail closed).

Use GitHub's **Report a vulnerability** button on the repository's Security tab. Please include an invented example, never real
personal data, and the commit you tested.

## What to report in public

An ordinary missed name or number in normal text, with no trick involved, is a detection gap: open a "Missed identifier" issue.
The published failure rates in [BENCHMARK.md](BENCHMARK.md) already say these exist.

## What happens next

This is a small project with one maintainer. Expect an answer within a week. Confirmed bypasses get a fix, a test in the attack
replay set (`bench/attack_replay.py`) so they cannot come back, and credit in the fix unless you prefer otherwise.

## Supported versions

Only the latest commit on `main` is supported. There are no releases yet.
