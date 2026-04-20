# Monty Architecture — Overview

_Status: stub. Populated during Phase 2 after `monty/` submodule is in place._

## Purpose
High-level map of pydantic-monty's internal subsystems, their locations in the
`monty/` submodule, and the trust boundaries relevant to our bounty research.

## Subsystems (to document)
See `MONTY_INTERNALS/` for per-subsystem deep dives:

- `01_parser.md` — source → AST
- `02_compiler_bytecode.md` — AST → IR / bytecode
- `03_interpreter_vm.md` — execution engine
- `04_object_model.md` — types, attrs, descriptors, MRO
- `05_memory_refcount.md` — allocation model, aliasing, cycles
- `06_exceptions.md` — exception creation, propagation, finalizers
- `07_async_runtime.md` — event loop, coroutines, cancellation
- `08_stdlib_shims.md` — sys / os / typing / asyncio / re / datetime / json / dataclasses
- `09_external_bridge.md` — host-callable boundary, marshalling, pause/resume
- `10_snapshot_resume.md` — serialization format, version skew, trust boundary
- `11_resource_limits.md` — memory / alloc / stack / time enforcement
- `12_ty_typechecker.md` — astral ty integration
- `13_pyo3_ffi.md` — unsafe catalog, lifetimes, GIL
- `14_error_reporting.md` — tracebacks, panics vs exceptions, info-leak paths

## Build info (to fill)
- Monty SHA: _TBD_
- Rust toolchain: _TBD_
- Cargo features used: _TBD_
- Python wheel version: _TBD_
