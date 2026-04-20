# 04 — Object model

## Source map

- `crates/monty/src/object.rs` (1391 lines) — `MontyObject` enum, type descriptors.
- `crates/monty/src/types/*.rs` — per-type behavior (LongInt, str, list, etc.).
- `crates/monty/src/builtins/*.rs` — 30+ builtins (abs, all, getattr, ...).
- `crates/monty/src/intern.rs` — `Interns<StringId>`, `FunctionId`.

## Invariant map

- `MontyObject` covers every runtime value. Variants `Repr(String)` and
  `Cycle(HeapId, String)` are documented as output-only but derive
  `Deserialize` (F-0005). See `10b_snapshot_serde_conversions.md`.
- `HeapId(usize)` is a bare arena index (F-0004) — no bounds check on
  deserialize.
- `isinstance` lives in `builtins/isinstance.rs`; MRO walk is the
  attacker's favorite surface.
- Descriptors are in the individual type files (`types/*.rs`); Monty
  has no user-defined descriptors yet.

## Attack surface

| Target | Campaign |
|---|---|
| Forged `HeapId` → type confusion | 6.G — H-SNAP-3 |
| Forged `MontyObject::Cycle` → repr gadget on resume | 6.G — H-SNAP-4 / F-0005 |
| `__class__` swap | 6.C — H-OBJ-1 (new) |
| MRO resolution with hostile `__mro_entries__` | 6.C |
| `getattr/setattr` dispatch bypass | 6.C — via `vm/attr.rs` |

## Hypotheses seeded

- **H-OBJ-1**: `__class__` assignment (if allowed) can retype a heap object.
- **H-OBJ-2**: builtin `id(obj)` leaks `HeapId` numeric value — info leak toward H-SNAP-3.
- **H-OBJ-3**: `type.__subclasses__()` enumeration reaches a host type.

## Probes (6.C campaign)

- A-014 — `id(x)` stability + numeric relationship to HeapId.
- A-015 — `type.__subclasses__()` on every builtin.
- A-016 — attempt `x.__class__ = y`.
