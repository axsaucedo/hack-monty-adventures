# 06 — Exceptions

## Source map

- `crates/monty/src/exception_public.rs` (455 lines) — `MontyException`, traceback format.
- `crates/monty/src/exception_private.rs` — `ExcType`, `RunError`, `RunResult`, `SimpleException`.
- `crates/monty/src/bytecode/vm/exceptions.rs` — raise/unwind.

## Model

- `MontyException { exc_type, message, traceback: Vec<StackFrame> }` — derives `Serialize`/`Deserialize` (crosses snapshot boundary).
- Frame-collapse heuristic: 3 consecutive identical frames, then `[Previous line repeated N more times]` (matches CPython).
- **No PyException on the attacker side** — Monty's exceptions are its own enum; host-side exceptions live in `monty-python/src/exceptions.rs`.

## Attack surface

| Target | Notes |
|---|---|
| Traceback leaks real file paths | `StackFrame` carries `CodeRange` — must not expose host absolute paths |
| Exception chain (`__cause__`) references a live heap object | Check serialization behavior |
| Forged `MontyException` with poisoned traceback | via H-SNAP-* |
| Finalizer ordering during unwind | drop-order bugs (6.L) |
| ExceptionGroup handling | PEP 654 semantics edges |

## Info-leak via traceback path

`StackFrame` records `file_name` (usually `"<python-input-0>"` or `"main.py"`).
If anywhere in the pipeline a real host path leaks into that field, it's
an info-leak of one path-bit. Not an escape by itself but valuable.

## Hypotheses seeded

- **H-EXC-1**: Traceback carries `file_name` that reveals host FS layout.
- **H-EXC-2**: `__context__` retains a `MontyObject::Repr` of a secret value evaluated during exception suppression.
