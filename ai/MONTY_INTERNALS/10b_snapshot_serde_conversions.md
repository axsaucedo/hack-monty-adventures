# 10b — Snapshot Serde conversions + `MontyObject` deserialization surface

_Deep dive. Follow-up to `10_snapshot_resume.md` focusing on the exact
attacker-writable fields on the resume wire._

## Entry points re-confirmed

`serialization.rs`:

- `load_snapshot` (`#[pyfunction]` line 564) → `deserialize_with_header`
  → `postcard::from_bytes::<SerializedSnapshot>(attacker_bytes)`.
- `load_repl_snapshot` (`#[pyfunction]` line 622) → same flow for
  `SerializedReplSnapshot`.

Both are registered on the `pydantic_monty` module. They are invoked
server-side inside the honeypot's `/run/` handler on attacker-supplied
bytes (SHA-256 gate is a plain integrity hash, not a MAC — see F-0002).

## Wire shape that the attacker fully controls

For the `Function` variant of `SerializedSnapshot` (serialization.rs:100+):

| field | type | attacker-controlled? |
| --- | --- | --- |
| `snapshot` | `SerdeFunctionSnapshot` (contains entire VM heap+stack via `FunctionCall<_>`) | **yes** |
| `script_name` | `String` | yes |
| `is_os_function` | `bool` | yes |
| `is_method_call` | `bool` | yes |
| `function_name` | `String` | yes |
| `args` | `Vec<MontyObject>` | **yes** — every variant |
| `kwargs` | `Vec<(MontyObject, MontyObject)>` | **yes** |
| `call_id` | `u32` | yes |

`SerializedReplSnapshot` adds `type_check_state: Option<TypeCheckState>`
which is also attacker-writable.

## Critical: `MontyObject` has derived `Serialize` + `Deserialize`

`crates/monty/src/object.rs:227-333` — the entire `MontyObject` enum
uses `#[derive(serde::Serialize, serde::Deserialize)]`. Rustdoc states
that several variants are _output-only_:

> **`Repr(String)`** — "This is output-only and cannot be used as an
> input to `Executor::run()`."
>
> **`Cycle(HeapId, String)`** — "This is output-only and cannot be used
> as an input to `Executor::run()`."

**These comments describe an invariant that is enforced only on the
`Executor::run()` path — not on snapshot resume.** Postcard is schema-
locked on the tag, but the tag space includes every variant derived.
Nothing in `load_snapshot` / `load_repl_snapshot` rejects `Repr` or
`Cycle` in the inbound `args`/`kwargs` before they are embedded in a
`PyFunctionSnapshot` and handed to `resume_with_result`.

## `HeapId(usize)` is forgeable

`crates/monty/src/heap.rs:38-39` — `pub struct HeapId(usize);` with
`#[derive(Clone, Copy, PartialEq, Eq, Hash, serde::Serialize, serde::Deserialize)]`.
The deserialize impl does a **bare `usize` read** with no bounds check
against the current heap. An attacker can:

1. Send `args = [MontyObject::Cycle(HeapId(0x2000), "[...]")]`.
2. Resume the snapshot. The server calls
   `PyFunctionSnapshot::from_deserialized(... args ...)` verbatim
   (`monty_cls.rs:1104-1117`) and stores them in `self.args`. No
   validation.
3. When the Python caller invokes `.resume(external_result=...)` on
   that snapshot, the original VM (stored in `snapshot`) is what
   resumes. The attacker-forged `args` surface only if the VM
   specifically reads `PyFunctionSnapshot.args` from Python before
   resume — which the official client does to display the pending call.

The higher-leverage attack is inside `snapshot` itself: the
`FunctionCall<T>` / `ReplFunctionCall<T>` types contain the entire
paused VM (Heap, Frames, call stack), all derived-Serde. Attacker can
mutate any `HeapId` reference anywhere in that tree to point into an
arena entry that holds a different Python type than the one the VM
thinks is there at resume time. This is classical **type confusion via
trusted-index-after-untrusted-write**.

## Near-term probes for H-SNAP-1

(To be encoded as rig attacks once `p6-snapshot-forger` lands.)

1. **P-SNAP-1a** — round-trip capture: make a `MontyRepl`, pause it on
   an OS call, dump the snapshot bytes, parse the postcard tree,
   re-emit unchanged, confirm it still resumes. This proves we can
   reliably forge.
2. **P-SNAP-1b** — forge `args[0] = MontyObject::Repr("GOT ROOT")` and
   resume. Observe whether the VM treats the `Repr` as an opaque string
   in downstream formatting (expected: yes) or crashes (informative).
3. **P-SNAP-1c** — forge a `MontyObject::Cycle(HeapId(k), "[...]")` for
   some `k` already populated on the host heap with a string. When the
   VM tries to realize the cycle back into a Value, does it dereference
   `k` and alias the host-owned string? If yes, we have host-heap-leak.
4. **P-SNAP-1d** — stamp `HeapId` shifts inside the captured heap so a
   reference that originally pointed at `Str("foo")` now points at a
   slot holding `Bytes(...)`; observe whether downstream VM ops on that
   slot treat it as the wrong type (type confusion → UB in worst case).
5. **P-SNAP-1e** — forge `type_check_state: Some(...)` on a non-REPL
   snapshot resumed via `load_repl_snapshot` (or vice versa); the
   variant-mismatch error at line 211 is `PyValueError`, which is a
   graceful path — confirm no panic, then probe
   `is_os_function`/`is_method_call` confusion: resume with
   `is_os_function=true` but give a non-OS snapshot. Check whether the
   `ExtFunctionResult` plumbing distinguishes (resume.rs is the pivot).

## Cross-references

- `ai/MONTY_INTERNALS/10_snapshot_resume.md` — wire format, header, MAC gap.
- `ai/MONTY_INTERNALS/15b_fs_overlay_and_direct.md` — refutes the
  companion "overlay symlink forgery" path.
- `ai/HYPOTHESES.md` — H-SNAP-1 retains top priority; H-SNAP-3
  (`HeapId` bounds) and H-SNAP-4 (`type_check_state` forge) are
  sharpened here.
- `ai/FINDINGS.md` — F-0002 already records the missing MAC; this
  deep dive extends the mechanism.

## Probe blockers

Building P-SNAP-1a+ requires a round-trip fixture: invoke `MontyRepl`,
pause on an OS call, capture bytes. `LocalMontyRunner` now runs
(iteration ~30), but it uses `Monty` not `MontyRepl` and does not yet
expose a pause/capture hook. Next rig work item: `rig/tools/snapshot_forger.py`
that drives a `MontyRepl` + registers an `OsFunction` that raises
`NOT_HANDLED`, then pickles the resulting `FunctionSnapshot`.
