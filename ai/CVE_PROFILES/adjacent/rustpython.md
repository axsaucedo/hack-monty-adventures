# RustPython — adjacent interpreter

RustPython is the most structurally similar project to Monty: a
pure-Rust Python runtime. Bug patterns translate almost directly.

## Landmark bugs

| Tracker | Year | Subsystem | One-liner |
|---|---|---|---|
| GHSA-93p2-j33w-88gh (RustPython 0.1.2) | 2020 | `vm::eval` | attacker-controlled `__class__` crash |
| `RustPython/RustPython#4068` | 2022 | `str.format` | format-spec parser panic |
| `#4421` | 2023 | `copy.deepcopy` | stack overflow via cycle |
| `#5030` | 2024 | `pickle` | loads-gadget chain |
| `#4997` | 2024 | builtin descriptors | `__subclasshook__` type confusion |
| `#5117` | 2024 | `dict` | iterator invalidation under mutation |

## Invariant patterns

1. **Descriptor `__get__` panic** — when a user-defined descriptor
   raises during type init, the VM used to leave half-initialized
   types visible. Transfer: Monty's `MontyObject::Class`
   construction path; 6.C.
2. **`copy.deepcopy` stack overflow** — cycle tracker relies on
   identity; HeapId-based identity is exactly what Monty uses, so
   the *equivalent* bug would be a cycle tracker missing a back-edge.
   Already implicated by `MontyObject::Cycle` (F-0005). 6.G/6.C.
3. **Iterator invalidation** — dict/list iterators not detecting
   modification. Monty's heap-traits audit should verify this.

## Monty equivalents

| RustPython bug | Monty file | Campaign |
|---|---|---|
| Descriptor panic | `monty/crates/monty/src/vm/*.rs`, `monty_cls.rs` | 6.C |
| deepcopy stack overflow | `monty/crates/monty/src/object.rs::Cycle` | 6.G + F-0005 |
| Iterator invalidation | `monty/crates/monty/src/stdlib/builtins/` | 6.C |
| Pickle gadget chain | `monty-python/src/serialization.rs` (snapshot, the closest equivalent) | 6.G |
