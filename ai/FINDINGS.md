# Findings

Confirmed-interesting behaviors that warrant deeper exploration. Not
necessarily exploits — anomalies, unexpected side effects, divergences from
CPython, leaked host info.

Format:
```
## F-NNNN · <family> · <severity: anomaly | info-leak | partial-escape | full-escape>
Discovered: <date> · <runner>
Summary: <one paragraph>
Minimal repro: rig/attacks/NNN_*.py
Reproduced on: local_monty | local_http | remote
Next steps: <list>
```

---

## F-0001 · external-bridge · anomaly (code-review)

Discovered: 2026-04-20 · code review (not yet run)
Summary: `crates/monty-python/src/external.rs::dispatch_method_call` calls
`py_self.bind(py).getattr(function_name)` with a **sandbox-supplied**
`function_name` string. Any host-provided globals dataclass whose attribute
graph reaches `SECRET` or `/app/secret.txt` becomes a direct read primitive.
The filter appears to be purely that `function_name` resolves to a callable
on the bound object; no allow-list.
Minimal repro: none yet (need to know the honeypot's globals shape).
Reproduced on: n/a (static analysis finding)
Next steps: H-EXT-1 — enumerate every `dir(obj)` for every object reachable
from the sandbox's host-provided globals.

## F-0002 · snapshot / postcard · anomaly (code-review)

Discovered: 2026-04-20 · code review (not yet run)
Summary: `crates/monty-python/src/serialization.rs` uses SHA-256 (not HMAC)
as the snapshot-wire integrity check. Since the snapshot bytes round-trip
through the untrusted client in the `/run/` resume protocol, the server
performs `postcard::from_bytes::<SerializedSnapshot>(attacker_bytes)` on
every resume, with recompute-your-own-hash being trivially valid. Postcard
is schema-locked so the attacker must match the declared shape, but
invariants enforced only at the `Serialize` side are forgeable.
Minimal repro: none yet.
Reproduced on: n/a (static analysis finding)
Next steps: H-SNAP-1, H-SNAP-2 — build `rig/tools/snapshot_forger.py` once
`LocalMontyRunner` is wired to `PyMonty`.

## F-0003 · stdlib shim · info-leak (code-review)

Discovered: 2026-04-20 · code review
Summary: `crates/monty/src/modules/os.rs` implements `os.getenv` and
`os.environ` as `OsCall(OsFunction::Getenv / GetEnviron)` — the sandbox
unconditionally yields to the host, and the host decides what to return.
Whether the bounty is winnable via `os.getenv("SECRET")` depends entirely
on whether the honeypot sanitizes its child env before starting Monty.
Minimal repro: `rig/attacks/002_os_getenv_secret.py` (queued, not yet written).
Reproduced on: n/a
Next steps: H-OS-1 — cheapest probe on the roadmap; run as first live test.

