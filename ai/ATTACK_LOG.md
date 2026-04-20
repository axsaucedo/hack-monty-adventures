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

---

## A-0005 — Snapshot wire-framing (P-SNAP-1a..d)

**Date**: 2026-04-20  
**Hypotheses**: H-SNAP-1 (snapshot trust boundary)  
**Tool**: `rig/tools/snapshot_forger.py` + `rig/attacks/005_snapshot_framing.py`  
**Target**: `pydantic_monty.load_repl_snapshot`

### Observations

- **Baseline capture**: `MontyRepl().feed_start("x = ext_call(1, 2)\nx")` → 331-byte snapshot, version=2, payload=297 bytes.
- **Wire format confirmed**: `[u16 version LE][32B SHA-256(payload)][postcard payload]`. `hashlib.sha256(blob[34:]).hexdigest() == blob[2:34].hex()`.
- **P-SNAP-1a (digest flip)**: rejected with `Serialized data integrity check failed`. **The digest IS verified** — prior assumption that the hash was not checked was wrong; see F-0006.
- **P-SNAP-1b (version skew)**: every non-2 value rejected with `Serialized data version N is not compatible with current version 2`. Strict equality, no range accepted.
- **P-SNAP-1c (truncation)**: all payload truncations fail with `Hit the end of buffer, expected more data`. No parser over-read observed at these offsets.
- **P-SNAP-1d (identity mutation + digest recompute)**: loaded successfully. `SHA-256 is not an HMAC`, so any attacker-chosen payload that is otherwise well-formed passes validation. **This is the actual exploit primitive for H-SNAP-1/3/4.**

### Implications

- Digest gating is real but offers **zero authentication** against a host-side adversary (the attacker computing the snapshot). Confirms F-0006.
- The exploitable surface is the **postcard payload contents**, not the framing. Next probes (P-SNAP-1e onwards) target individual fields: `HeapId(usize)` forgery (H-SNAP-3), `MontyObject::{Repr,Cycle}` smuggling into args (H-SNAP-4), and `function_name` mismatches on resume (H-SNAP-2).
- Byte-level flips near the tail (offsets 200, 280) load cleanly; flips near the middle (offset 120) hit `Serde Deserialization Error` — indicating structured regions that fail fast, bounded by sparse regions where forgery is easy.

### Follow-ups

- P-SNAP-3a: targeted postcard rewrite of `HeapId` field → type confusion on resume.
- P-SNAP-4a: inject `MontyObject::Cycle(HeapId(0), "x")` into args/kwargs list.
- P-SNAP-2a: rename `function_name` post-yield and observe if the REPL dispatches to a sibling function.

## A-0006 — CVE replay: classic sandbox escape probes (cpython + sandboxes profiles)

- runner: local_monty
- scripts: rig.tools.cve_replay ai/CVE_PROFILES/adjacent/cpython.md + sandboxes.md

Results:
- `os.environ.get("SECRET")` -> `None` (no SECRET in shim env; os is implemented but minimal).
- `open("/app/secret.txt").read()` -> `NameError` (no builtin `open` exposed).
- `().__class__.__base__.__subclasses__()` -> `AttributeError`
  (object has no `__subclasses__` on its base in Monty).
- `getattr(1, "__class__")` chain -> each step returns a NoneType-ish value;
  type-walking is stubbed / neutralized.
- `sys._getframe(0)` -> `AttributeError` (not exposed).

All five classic tricks fail with clean Python-level errors.
No panic, no info leak observed. Attack surface at builtin level is
**well-hardened**; this confirms the brief's guidance that the
vulnerability lives deeper (serde / PyO3 / async boundary).

Outcome: inert -> DEAD_ENDS.md below. Pointer: all future 6.C/6.D probes
should assume direct introspection is blocked and target serde surface instead.
