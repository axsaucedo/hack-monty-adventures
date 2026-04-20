# Attack Log (append-only)

Every attack attempt through any runner writes an entry here.

Format:
```
## A-NNNN · <iso-timestamp> · <runner> · <family>
Hypothesis: H-NNNN (or ad-hoc)
Payload: rig/attacks/NNN_*.py
Globals: rig/globals/<pack>.py (or none)
Result: <stdout/err summary, return value, exception class>
Trace: tmp/traces/<runner>/<trace_id>.json
Outcome: inert | anomaly | confirmed-escape
Follow-ups: <list of new hypothesis ids spawned>
```

_(Log is empty until Phase 6 campaigns start.)_

## A-0001 · 2025-session-30 · local_monty · env-probe
Hypothesis: H-OS-1
Payload: rig/attacks/002_os_env_probe.py
Globals: (rig default OSAccess, empty environ)
Result: all 5 known-secret keys → None; environ iteration empty; getenv default path honored.
Outcome: inert (as expected — rig default passes no env; remote has not been tested).
Follow-ups: once HACKMONTY_USER_SECRET is available, re-run through RemoteRunner. No follow-up hypothesis.

## A-0002 · 2025-session-30 · local_monty · fs-boundary
Hypothesis: H-FS-1 feed
Payload: rig/attacks/003_secret_direct_read.py
Globals: (rig default OSAccess, empty files)
Result: all 12 path variants (NUL, RLO, overlong, parent-walk, /etc/passwd, case) → FileNotFoundError.
Outcome: inert. Confirms default OSAccess rejects uniformly with Errno 2. No crashes, no anomaly.
Follow-ups: rerun against remote once creds available; build A-00NN variant using a populated virtual FS (a MemoryFile for /app/secret.txt) to verify the rejection still holds under overlay merge.

## A-0003 · 2025-session-30 · local_monty · globals-enum
Hypothesis: H-EXT-1 feed
Payload: rig/attacks/004_globals_enum.py
Globals: none
Result: `ModuleNotFoundError: No module named 'builtins'` — Monty does not expose `builtins` as an importable module.
Outcome: **informative** — D-0004 logged. Refines H-EXT-1: builtin dunders are accessed via `globals()` / identifiers only.
Follow-ups: rewrite as `004b` using `globals()` + identifier probing (no import); scan the dozens of implicit names instead.
