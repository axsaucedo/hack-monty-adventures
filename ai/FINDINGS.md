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


## F-0004 · snapshot · `HeapId` has no bounds check on deserialize (code-review)

Discovered: 2026-04-20 · code review
Summary: `crates/monty/src/heap.rs:38-39` — `pub struct HeapId(usize)`
derives `serde::Deserialize`. An attacker-supplied snapshot can embed
`HeapId(n)` for any `n: usize`, and the derive reads the value verbatim
with no check against the live heap's allocated range.
The live snapshot resume path (`postcard::from_bytes::<SerializedSnapshot>`
at `monty-python/src/serialization.rs:573`) deserializes an entire VM
heap-and-stack tree full of `HeapId` references; mutating one to point
at a slot with a different `HeapItem` tag is a direct **type confusion
via trusted-index-after-untrusted-write**. See also F-0002.
Minimal repro: none yet — blocked on `p6-snapshot-forger`.
Next steps: H-SNAP-3, H-SNAP-4.

## F-0005 · snapshot · `MontyObject::{Repr, Cycle}` are deserializable but documented output-only (code-review)

Discovered: 2026-04-20 · code review
Summary: `crates/monty/src/object.rs:227-333` — `MontyObject` has a
blanket `#[derive(serde::Serialize, serde::Deserialize)]`, yet
rustdoc for the `Repr(String)` and `Cycle(HeapId, String)` variants
explicitly states "This is output-only and cannot be used as an input
to `Executor::run()`." The `Executor::run()` path validates inputs, but
`load_snapshot` / `load_repl_snapshot` do not — the deserialized
`args`/`kwargs` are threaded straight into `PyFunctionSnapshot` (see
`monty_cls.rs:1104-1117`). The claimed invariant is not enforced on
the snapshot-resume wire.
Minimal repro: none yet — blocked on `p6-snapshot-forger`.
Next steps: H-SNAP-4 probe P-SNAP-1c.

---

## F-0006 — Snapshot integrity hash is SHA-256, not HMAC

**Status**: confirmed empirically (attack A-0005).  
**Source**: `monty/crates/monty-python/src/serialization.rs` (framing) + `rig/attacks/005_snapshot_framing.py`.

### Evidence

1. Empirical: `hashlib.sha256(blob[34:]).hexdigest() == blob[2:34].hex()` on a live snapshot dump.
2. Empirical: digest-flipped blob is rejected with `Serialized data integrity check failed` (so the check is real).
3. Empirical: identity-mutation + digest-recompute is accepted — no keyed verification.

### Upgrade path for the fix

A host-trust boundary would need either:
- An HMAC keyed with a secret only the trusted emitter has, or
- A signature (ed25519/etc.), or
- An explicit "untrusted input" gate that re-validates every heap reference, object-kind, and length prefix post-deserialize.

### Attacker leverage

Any attacker who holds a snapshot blob can replace the payload with an arbitrary postcard-encoded `FunctionSnapshot` (subject to the postcard schema the `Deserialize` impls accept) and the loader will accept it. This is the engine for H-SNAP-1/3/4.
