# MicroPython / CircuitPython — adjacent interpreter

Very different target (embedded), but the pattern set overlaps:
small stdlib + aggressive optimization = occasional correctness
bugs that rhyme with sandbox escapes.

## Landmark bugs

| Tracker | Year | One-liner |
|---|---|---|
| `micropython/micropython#6535` | 2020 | `eval` buffer overflow on oversized constants |
| `#8457` | 2022 | `str.format` recursion bomb (stack overflow) |
| `#10041` | 2023 | `bytes` copy-on-write alias write |
| `#11820` | 2023 | `array.array` out-of-bounds on negative index |
| `adafruit/circuitpython#8392` | 2024 | filesystem API traversal via `..` on locked-down target |

## Invariant patterns

1. **Small-int / big-int boundary** — platforms optimize small ints
   into tagged pointers; bugs appear at the boundary where a value
   overflows into a heap-allocated big-int. Transfer: Monty uses
   `num-bigint`; check `int.__add__` at the promote boundary (6.N).
2. **Slice OOB** — negative indices interacting with slice stride.
   Transfer: `monty/crates/monty/src/stdlib/builtins/list.rs`. 6.O.
3. **Filesystem API traversal** — `..` handling in a constrained
   FS. Transfer: Monty's `path_security.rs` (already audited in
   `MONTY_INTERNALS/15_path_security.md`). 6.E.1.

## Monty equivalents

| MicroPython bug | Monty file | Campaign |
|---|---|---|
| Int promotion | `stdlib/builtins/int.rs` | 6.N |
| Slice OOB | `stdlib/builtins/list.rs`, `str.rs` | 6.O |
| FS traversal | `fs/path_security.rs` | 6.E.1 |
