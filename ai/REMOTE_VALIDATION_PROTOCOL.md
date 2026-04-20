# Remote Validation Protocol

_Status: stub. Finalized before any remote runs._

## Preconditions
- `HACKMONTY_USER_SECRET` set in the environment (never committed).
- Candidate reproduces anomaly or escape locally on `local_monty` and
  `local_http`.
- Payload does NOT contain any of our other secrets, tokens, or PII (remote
  traffic is Logfire-public).

## Procedure
1. Compute `User: sha256(HACKMONTY_USER_SECRET)`.
2. Issue request via `rig/runners/remote.py`; enforce polite pacing
   (≤ 1 req/s unless explicitly increased).
3. Archive request/response + Logfire trace URL under
   `tmp/traces/remote/<trace_id>.json`.
4. If escape confirmed: copy the minimal PoC + evidence into
   `ai/DISCLOSURE_TEMPLATE.md` for the user to submit via the bounty form.

## Safety rails
- No DoS: bounded concurrency, backoff on 5xx / 429.
- Never iterate fuzzed payloads against remote — local only.
- Autopilot skips remote entirely when `HACKMONTY_USER_SECRET` is unset.
