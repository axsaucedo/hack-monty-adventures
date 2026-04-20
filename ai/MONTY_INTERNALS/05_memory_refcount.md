# 05 — Memory / heap / refcount

## Source map

- `crates/monty/src/heap.rs` (1673 lines) — `Heap`, `HeapId`, `HeapReader`, `HeapGuard`.
- `crates/monty/src/heap/heap_entries.rs` — paged arena (`MaybeUninit<HeapValue>`).
- `crates/monty/src/heap_data.rs` — per-object data definitions.
- `crates/monty/src/heap_traits.rs` — drop protocol (`ManuallyDrop`).

## Model

Not CPython-style refcounting. Monty uses an **arena with explicit
tracing / cycle detection**. Objects live in `Box<[MaybeUninit<HeapValue>; PAGE_SIZE]>`
pages. `HeapId(usize)` is an index, not a pointer. Cycle detection runs
periodically; `MontyObject::Cycle` marks objects that are in an active
cycle trace.

## `unsafe` audit (ref: `MONTY_INTERNALS/13_pyo3_ffi.md`)

All 24 `unsafe` blocks in the monty core crate live here. They divide into:

1. **Lifetime casts** (`heap.rs` BorrowedHeapRead/Mut) — tied to an
   externally held guard object that statically enforces non-aliasing.
2. **MaybeUninit reads** (`heap_entries.rs`) — protected by the
   initialization invariant (`HeapId`s are only minted for initialized slots).
3. **ManuallyDrop takes** (`heap_traits.rs`) — drop ordering during
   heap teardown.

Every `unsafe` here assumes attacker-controlled `HeapId` values are
bounds-valid and point at initialized slots. **H-SNAP-3 attacks exactly
this assumption.**

## Attack surface

| Target | Campaign |
|---|---|
| Forged HeapId → UB in `get_inner` | 6.G — H-SNAP-3 (top) |
| Cycle tracker missed back-edge | 6.G + 6.C |
| Drop ordering exposes post-drop reference | 6.L |
| Heap exhaustion | NOT A VALID TARGET (DoS, out of scope) |

## Hypotheses seeded

- **H-HEAP-1** (same as H-SNAP-3): HeapId(usize::MAX) on resume.
- **H-HEAP-2**: cycle-tracker false negative via forged Cycle variant.
- **H-HEAP-3**: drop during exception unwind → use-after-drop on subclass storage.
