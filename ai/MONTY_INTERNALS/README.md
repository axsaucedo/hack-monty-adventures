# MONTY_INTERNALS — index

Per-subsystem deep dives into `pydantic/monty`. Each file maps to Phase 2
sub-sections in `plan.md` / `TESTING_PLAN.md`. Numbering is stable; new
entries append.

| #  | File                                            | Subsystem                                    | Status   |
| -- | ----------------------------------------------- | -------------------------------------------- | -------- |
| 01 | `01_parser.md`                                  | Parser / lexer                               | planned  |
| 02 | `02_compiler_bytecode.md`                       | Compiler + bytecode                          | planned  |
| 03 | `03_interpreter_vm.md`                          | VM execution                                 | planned  |
| 04 | `04_object_model.md`                            | Types / descriptors / MRO                    | planned  |
| 05 | `05_memory_refcount.md`                         | Heap, aliasing, guards                       | planned  |
| 06 | `06_exceptions.md`                              | Exception machinery                          | planned  |
| 07 | `07_async_runtime.md`                           | asyncio shim + loop                          | planned  |
| 08 | [`08_stdlib_shims.md`](08_stdlib_shims.md)      | os/sys/pathlib/re/json/datetime/math/typing  | **done (first pass)** |
| 09 | [`09_external_bridge.md`](09_external_bridge.md) | Host ↔ sandbox (OsFunction/ExtFunction)     | **done (first pass)** |
| 10 | [`10_snapshot_resume.md`](10_snapshot_resume.md) | postcard snapshots, resume semantics         | **done (first pass)** |
| 10b| [`10b_snapshot_serde_conversions.md`](10b_snapshot_serde_conversions.md) | `Serde*Snapshot` ↔ `Either*Snapshot`, `MontyObject`/`HeapId` deser surface | **done (first pass)** |
| 11 | `11_resource_limits.md`                         | Memory/alloc/stack/time caps                 | planned  |
| 12 | `12_ty_typechecker.md`                          | `ty` integration                             | planned  |
| 13 | [`13_pyo3_ffi.md`](13_pyo3_ffi.md)              | monty-python + every `unsafe` block          | **done (first pass)** |
| 14 | `14_error_reporting.md`                         | Tracebacks, panic paths, host info leaks     | planned  |
| 15 | [`15_path_security.md`](15_path_security.md)    | `fs::path_security` — the hard boundary      | **done (first pass)** |
| 15b| [`15b_fs_overlay_and_direct.md`](15b_fs_overlay_and_direct.md) | `fs::{direct,overlay,dispatch}` backends | **done (first pass)** |

"First pass" = deep enough to drive Phase 6 hypothesis generation; will be
revised as we learn more during attack campaigns.
