# 07 — Async runtime

## Source map

- `crates/monty/src/asyncio.rs` — `CallId`, `TaskId`, futures.
- `crates/monty/src/bytecode/vm/async_exec.rs` — async execution loop.
- `crates/monty/src/bytecode/vm/scheduler.rs` — task scheduler.
- `crates/monty/src/modules/asyncio.rs` — stdlib shim.
- `crates/monty-python/src/monty_cls.rs::feed_run_async` — Python-facing API.

## Model

Coroutines live inside the VM (not Python coroutines). `await` yields
to the scheduler; external awaits surface as `FutureSnapshot` which the
host resolves and `resume`s. Tokio is only used on the host side, via
`pyo3-async-runtimes` (tokio-runtime feature).

## Attack surface

| Target | Campaign |
|---|---|
| Cross-task heap reference via forged `TaskId` | 6.G + 6.K |
| `spawn_blocking` during resume holds GIL incorrectly | 6.J + 6.K |
| Cancellation + finalizer race | 6.K |
| Task id aliased between snapshot and reload | H-SNAP-2 adjacent |

## Hypotheses seeded

- **H-ASYNC-1**: forged `TaskId` in a resumed snapshot references a different task's state.
- **H-ASYNC-2**: `feed_run_async` cancellation while VM is mid-instruction leaves heap half-mutated.
- **H-ASYNC-3**: lazily-taken REPL (documented behavior of `feed_run_async`) can be raced by a second caller.
