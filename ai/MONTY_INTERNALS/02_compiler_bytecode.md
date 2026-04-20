# 02 — Compiler + bytecode

## Source map

- `crates/monty/src/bytecode/compiler.rs` (3343 lines) — AST→bytecode.
- `crates/monty/src/bytecode/code.rs` — `Code`, `ExceptionEntry`.
- `crates/monty/src/bytecode/op.rs` — `Opcode` enum.
- `crates/monty/src/bytecode/builder.rs` — `CodeBuilder`, `JumpLabel`.

## Key invariants (from source + comments)

- `MAX_CALL_ARGS = 255` — operands use `u8`. 256+ args rejected at compile.
- Exception table structured around `ExceptionEntry` ranges (start IP, handler IP).
- Opcodes are stackish; compiler tracks stack depth statically for correctness.
- All scope resolution (`NameScope::{Local,Cell,Free,Global,Builtin}`) happens here.

## Attack surface

| Target | Where | Notes |
|---|---|---|
| u8 overflow on call-arg count | `compiler.rs::MAX_CALL_ARGS` | Correctly rejected at 255+. Worth a regression test. |
| Stack-depth miscount | builder stack tracking | If a peephole removes an op that emits a value, stack can underflow at runtime → VM panic (not escape, but anomaly). |
| Exception table edge | `ExceptionEntry` | Overlapping ranges could pick the wrong handler. |
| Constant-pool aliasing | `Code::consts` | A mutable object in the const pool escapes if ever unfrozen. |

## Serde surface

`Code` and `ExceptionEntry` implement `Serialize`/`Deserialize` through
`serde` derives further down the call chain (indirectly via snapshot
types). Any forged snapshot can inject an arbitrary `Code` — see
H-SNAP-4 downstream.

## Hypotheses seeded

- **H-BC-1**: forged snapshot with `ExceptionEntry` ranges overlapping → handler dispatch confusion.
- **H-BC-2**: constant pool entries with mutable objects (e.g. `MontyObject::List` that shouldn't land there).
- **H-BC-3**: jump target landing *inside* a multi-byte operand → arbitrary opcode reinterpretation (classic bytecode-confusion CWE).

## Probes (6.B campaign)

- A-011 — forged `Code.consts` with a live heap-id.
- A-012 — exception-table entry where `handler_ip` is mid-instruction.
- A-013 — jump target at odd offset.

All 6.B probes require the snapshot forger (p6-snapshot-forger, done).
