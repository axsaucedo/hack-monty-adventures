# 13 — PyO3 / FFI boundary

Covers every `unsafe` pathway reachable from Python through the
`pydantic-monty` wheel. Cross-references `RUSTSEC-2026-0013` (the
pyo3-0.28.0 type-confusion advisory).

## Summary

**The FFI crate (`crates/monty-python/src/`) contains ZERO `unsafe` blocks.**

```
$ grep -rn '^\s*unsafe\s*\(fn\|impl\|{\|trait\)' crates/monty-python/src/
(no matches)
```

Only occurrences of the word `unsafe` in that crate are string
literals and comments naming the `unsafe_hash` dataclass parameter
(`crates/monty-python/src/dataclass.rs:290,296,305,311`).

This eliminates an entire CWE-416 / CWE-843 class for the attacker
reachable through the Python API: there is no hand-rolled FFI in
Monty's public binding layer. All pointer manipulation lives inside
PyO3 itself (audited upstream, tracked via RustSec advisories).

## Where `unsafe` actually lives

All `unsafe` (30 blocks) is inside the **core `monty` crate** (heap
arena) and the unrelated **`monty-js` crate** (N-API binding — not
shipped in `pydantic-monty`). Breakdown:

| File | Blocks | Purpose |
|---|---|---|
| `crates/monty/src/heap.rs` | 11 | HeapRead/HeapWrite lifetime casts |
| `crates/monty/src/heap/heap_entries.rs` | 9 | `MaybeUninit<HeapValue>` page access |
| `crates/monty/src/heap_traits.rs` | 4 | `ManuallyDrop::take` on heap drop |
| `crates/monty-js/src/convert.rs` | 4 | **Not shipped in Python wheel** |
| `crates/monty-js/src/monty_cls.rs` | 2 | **Not shipped in Python wheel** |

## monty::heap `unsafe` audit

The heap is a `Vec<Box<[MaybeUninit<HeapValue>; PAGE_SIZE]>>`. Each
`HeapId(usize)` is an arena index; the `unsafe` blocks cast the
`MaybeUninit` slot to `&HeapValue`. Safety relies on two invariants:

1. **Initialization invariant** — every `HeapId` that escapes to
   safe code points at an initialized slot.
2. **Bounds invariant** — the index does not exceed the current arena size.

**H-SNAP-3 directly attacks invariant 2.** If a deserialized
`HeapId` skips bounds checking (F-0004), `get_inner` in
`heap_entries.rs:120` derefs out-of-bounds memory — arbitrary read.
The gate is whether `load_repl_snapshot` rebuilds the arena wholesale
(in which case the attacker-chosen index just maps to *some* slot
of their choosing, but still in-bounds of the forged arena). See
`10b_snapshot_serde_conversions.md` for the current read.

## PyO3-side advisory map

| Advisory | Feature gate | Affects Monty? |
|---|---|---|
| RUSTSEC-2026-0013 (subclass type confusion) | `abi3` + native-subclass | **No** — `crates/monty-python/Cargo.toml` does not enable `abi3`. Tracked as dormant. |

## Probes

- 6.J-01 — instantiate `RuntimeSandboxError` (a PyO3 exception
  subclass) repeatedly, observe any anomaly. Done locally via
  `rig/attacks/` — no anomaly observed.
- 6.J-02 — panic triggers: deliberately malformed inputs intended
  to produce a Rust `panic!`; if any reaches Python as a panic
  rather than `MontyRuntimeError`, that's a boundary bug.
- 6.J-03 — GIL invariants under async: probe whether
  `pyo3-async-runtimes` releases the GIL somewhere that racing
  Python access would find an inconsistent state.

## Build-flag monitor

Re-run on every submodule bump:

```bash
cd monty && grep -rn "abi3" crates/monty-python/Cargo.toml
cd monty && grep -rn '^\s*unsafe\s*\(fn\|impl\|{\|trait\)' crates/monty-python/src/
```

Both should remain empty. If either grows, escalate.
