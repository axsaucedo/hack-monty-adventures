# 10 — Snapshot / Resume Format (deep dive)

Files audited:
- `crates/monty-python/src/serialization.rs` (762 LOC — this file)
- `crates/monty-python/src/repl.rs` (1172 LOC — uses it)
- `crates/monty/src/fs/overlay_state.rs` (161 LOC — confirming what is NOT in the snapshot)

## Wire format

```
[version: u16 LE] [sha256(payload): 32 bytes] [postcard payload]
```

- `SERIALIZATION_VERSION = 2` (`serialization.rs:38`). Wire-skew rejected with `PyValueError("Serialized data version N is not compatible with current version 2")`.
- Header size: `HEADER_SIZE = 34` bytes.
- `deserialize_with_header` flow:
  1. length check (>= 34),
  2. u16 LE version compare,
  3. SHA-256 over the payload,
  4. constant-time-ish compare of 32 bytes (actually `slice == slice`, _not_ constant-time; but this isn't a MAC so timing doesn't matter),
  5. `postcard::from_bytes::<T>(payload)`.

## Trust-boundary observation (CRITICAL)

**The SHA-256 is an integrity hash, NOT a MAC.** Anyone holding the payload
can recompute a valid digest. This protects only against accidental
corruption, not against a malicious client.

In the hackmonty protocol, the snapshot bytes round-trip:

```
server  ─(emit Function/NameLookup/Future event + snapshot bytes)→  client
                                                                      │
                                                                      ↓ (free to mutate)
server  ←(resume with result + snapshot bytes, re-hashed)──────────  client
                     │
                     └─→ load_snapshot(bytes) — a #[pyfunction] called
                         by the server, NOT by sandbox user code.
```

Therefore: **the honeypot server performs `postcard::from_bytes::<SerializedSnapshot>(attacker_controlled_bytes)` every time a run resumes.** This is a textbook untrusted-deserialization surface, already rated "dangerous" across the language ecosystem (cf. Python pickle, Java ObjectInputStream, Ruby Marshal, .NET BinaryFormatter).

Postcard is a _non-self-describing_ format (schema-locked), so the attacker
must match the `SerializedSnapshot` / `SerializedReplSnapshot` schema
byte-for-byte. That raises the cost but does not structurally prevent:

1. **Out-of-range enum discriminants** → `postcard::Error` (benign, returns `PyValueError`).
2. **Invariant violations in `Deserialize` impls** — if any `Deserialize` for a `MontyObject` sub-variant, heap reference, or VM state field trusts the input to uphold an invariant that `Serialize` always maintains, the attacker can violate it.
3. **Integer / length abuse** — vec lengths decoded from varint. If a downstream consumer pre-allocates `Vec::with_capacity(len)` without bounds, a tiny payload can request gigabytes. `postcard` itself does bound via remaining-input checks, but `Deserialize` impls that call `visit_seq(SeqAccess)` with premature `with_capacity` can still misbehave. Low-value (DoS is out of scope) but catalogue it.

## What IS in the snapshot

Looking at `SerializedSnapshot` / `SerializedReplSnapshot` (lines 100–163):

| Field | Type | Attacker-controllable in wire echo? |
|---|---|---|
| `snapshot: Serde{Function,Lookup,Future}Snapshot` | wire-type re-shape of `Either*Snapshot` | yes (VM state) |
| `script_name` | `String` | yes |
| `is_os_function`, `is_method_call` | `bool` | yes — flips dispatch branches |
| `function_name` | `String` | yes — **feeds into `getattr(self_obj, function_name)`** per `09_external_bridge.md` — but only when combined with a matched snapshot |
| `args: Vec<MontyObject>` | | yes |
| `kwargs: Vec<(MontyObject, MontyObject)>` | | yes |
| `call_id: u32` | | yes — used for re-matching pending call; mismatch normally errors |
| `type_check_state: Option<TypeCheckState>` | | yes (REPL variant) |

## What is NOT in the snapshot (good news for the defender)

- **`OverlayState` is not `Serialize`/`Deserialize`.** `crates/monty/src/fs/overlay_state.rs` has no serde impls. Confirmed by `grep -n "Serialize\|Deserialize" overlay_state.rs` returning empty.
  - Consequence: my earlier hypothesis — "forge `RealFileRef { host_path: '/app/secret.txt' }` via resume echo" — **is refuted**. The overlay state is reconstructed per-run server-side and never crosses the wire.
- **`MountTable` is not serialized** either (no serde impls in `fs/mount_table.rs`). Mounts are established by the server, not by the sandbox.

## Residual attack hypotheses

H-SNAP-1 (high): **Untrusted postcard → VM heap/frame state corruption**.
The `Serde*Snapshot` types expose the interpreter's saved call state. A
crafted snapshot could put the VM into a state the `Serialize` side would
never produce, and the VM invariants (e.g. "heap index X always has kind Y",
"frame locals count matches bytecode signature") may be assumed by hot-path
code. Cost: audit every `Deserialize` impl in `monty/src/heap*`, `frame*`,
`bytecode/` and every `MontyObject` variant. High-effort, high-reward.

H-SNAP-2 (medium): **`function_name` replay across `call_id`**. If the server
matches resume payloads to pending calls by `call_id` but does not re-verify
that the `function_name` / `is_os_function` flags on the incoming snapshot
match the pending call, the sandbox could substitute a different function
name, causing the VM to credit the result of OS call A to pending call B.
Needs a read of `repl.rs:handle_repl_os_call` and friends.

H-SNAP-3 (medium): **Postcard varint length abuse** for DoS-adjacent memory
pressure that flips another invariant (e.g. allocator exhaustion causing
half-initialized objects). Out-of-scope as pure DoS but a primitive if it
leaves the VM in an observable inconsistent state.

H-SNAP-4 (low): **TypeCheckState smuggling** (REPL variant only) — if
`TypeCheckState` contains any `PathBuf`s or interned strings that influence
later dispatch, forgery could be useful. Needs a read of `TypeCheckState`.

## Immediate next actions

1. Read the `impl Deserialize for MontyObject` (or derive attributes) — any custom deserializer is a forgery-primitive candidate.
2. Read `Serde{Function,Lookup,Future}Snapshot::{from,into}` conversions (lines 166+ of `serialization.rs`) — these _are_ custom code, likely source of invariant-pinning bugs.
3. Read `repl.rs:handle_repl_os_call` and the resume-matching logic to test H-SNAP-2.
4. Build a rig tool `rig/tools/snapshot_forger.py`:
   - capture snapshot bytes from a real local run,
   - parse with a mirror `serde`-compatible schema,
   - re-emit with targeted field mutations,
   - replace the bytes in the resume payload and observe the server's response.

This is the highest-priority surface uncovered so far. Update `HYPOTHESES.md`.
