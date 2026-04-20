# 03 — Interpreter VM

## Source map

- `crates/monty/src/bytecode/vm/mod.rs` (1979 lines) — main `Vm` + dispatch.
- `crates/monty/src/bytecode/vm/call.rs` — `CallResult`, call dispatch.
- `crates/monty/src/bytecode/vm/scheduler.rs` — coroutine scheduling.
- `crates/monty/src/bytecode/vm/exceptions.rs` — raise/unwind.
- `crates/monty/src/bytecode/vm/async_exec.rs` — async execution loop.
- `crates/monty/src/bytecode/vm/attr.rs` — getattr/setattr dispatch.
- `crates/monty/src/bytecode/vm/{binary,compare,collections,format}.rs`.

## Model

Stack-based VM with per-frame IP. Operand stack + call stack. Each frame
owns its IP; resume after external yield is IP-restoration. The VM
interacts with:

- `Heap` via `HeapId` references.
- `Interns<StringId>` and `FunctionId` for deduplicated strings/functions.
- `Scheduler` for coroutine pause/resume.
- `ResourceTracker` for allocation/CPU budgets.
- `PrintWriter` for stdout captured by callers.
- `OsFunction` trait object for filesystem/environ lookups.

## Attack-relevant invariants

- **Frame integrity**: `resume_with_result` (monty_cls.rs:1129) restores
  frame state verbatim from a snapshot. Every field must pass sanity
  checks or the dispatcher operates on poisoned state.
- **Stack depth**: compiler pre-computes; VM does not re-check. Out-of-
  sync bytecode (H-BC-3) could pop past the stack.
- **Scheduler re-entrance**: async path can interleave tasks. Any heap
  mutation that isn't reflected back into a paused task's `HeapId`
  lookup is a TOCTOU-shaped bug.

## Hypotheses seeded

- **H-VM-1**: forged frame with oversized stack or `ip` past `code.len()` — check bounds.
- **H-VM-2**: scheduler task id forgery — cross-task heap reference.
- **H-VM-3**: `resume` followed by an exception unwind that doesn't pop the correct number of frames.

## Probes (6.B/6.K/6.L)

All require snapshot forger.
