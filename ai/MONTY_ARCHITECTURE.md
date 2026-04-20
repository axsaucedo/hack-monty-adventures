# Monty Architecture — Overview

Pinned to upstream SHA `4a942bb6ad9d4fe84a48a59fb87d671aea74e04f`.

## Workspace (Cargo)
9 crates:
- `monty` — the core interpreter library (lib.rs re-exports `MontyRun`, `MontyRepl`, `MontyException`, resource/heap/fs types).
- `monty-cli` — command-line runner (default workspace member).
- `monty-python` — PyO3 wheel (this is what `pydantic-monty` on PyPI ships; what hackmonty.com calls).
- `monty-js` — WASM/Node binding.
- `monty-type-checking`, `monty-typeshed` — integrates astral's `ty` typechecker.
- `monty-datatest`, `monty-bench` — test harnesses.
- `fuzz` — cargo-fuzz targets (upstream fuzzers; useful for us).

## Toolchain
- Rust edition 2024, `rust-version = 1.90`.
- No `rust-toolchain.toml` in the repo; CI pins via workflow.
- Upstream deps pinned at specific git revs:
  - ruff (parser, ast, db, stdlib) @ `6ded4bed1651e30b34dd04cdaa50c763036abb0d`
  - ty (python-semantic, module-resolver, vendored) @ same rev
  - salsa @ `53421c2fff87426fa0bb51cab06632b87646de13`
- Snapshot serialization: **postcard**.
- Regex: **fancy-regex** (not `regex` crate — supports backrefs/lookaround).
- JSON: **jiter** (+ `serde_json` for some paths).
- Big integers: **num-bigint**.
- Date/time: **chrono** + **speedate**.
- Hash: **ahash**, **hashbrown**.

## Core crate (`crates/monty/src`)
Top-level modules and what each owns (32 files/modules):

| File / module | Responsibility |
|---|---|
| `parse.rs` | Source → AST via ruff_python_parser |
| `prepare.rs` | AST → bytecode pipeline entry |
| `bytecode/` | IR, compiler, VM — **6.1k lines of VM** |
| `bytecode/vm/` | execution engine: `attr.rs`, `binary.rs`, `call.rs`, `collections.rs`, `compare.rs`, `exceptions.rs`, `format.rs`, `async_exec.rs`, `scheduler.rs`, `mod.rs` |
| `heap/`, `heap.rs`, `heap_data.rs`, `heap_traits.rs` | Custom heap with read/write guards — aliasing/use-after-drop compile-fail tests (see `cfg(heap_reader_compile_fail_test_*)` in workspace Cargo.toml) |
| `value/` | Tagged value repr |
| `types/` | Built-in types (26 files): `str`, `bytes`, `dict`, `list`, `tuple`, `set`, `range`, `iter`, `slice`, `module`, `property`, `namedtuple`, `dataclass`, `long_int`, `path`, `re_match`, `re_pattern`, `date`, `datetime`, `timedelta`, `timezone`, `dict_view`, `py_trait`, `type` |
| `builtins/` | Built-in functions (34 files): `abs`, `all`, `any`, `bin`, `chr`, `divmod`, `enumerate`, `filter`, `getattr`, `hasattr`, `hash`, `hex`, `id`, `isinstance`, `len`, `map`, `min_max`, `next`, `oct`, `ord`, `pow`, `print`, `repr`, `reversed`, `round`, `setattr`, `sorted`, `sum`, `type_`, `zip` |
| `modules/` | Stdlib shims: `asyncio`, `datetime`, `json/`, `math`, `os`, `pathlib`, `re`, `sys`, `typing` |
| `fs/` | **The FS bridge.** `mount_table`, `mount_mode` (ReadOnly/ReadWrite/OverlayMemory), `overlay`, `overlay_state`, `path_security`, `dispatch`, `direct`, `error` |
| `asyncio.rs` | Async execution glue (extension point for host-resolved futures) |
| `exception_private.rs`, `exception_public.rs` | Internal + public exception types; `MontyException`, `ExcType`, stack frames, code locations |
| `expressions.rs`, `fstring.rs`, `function.rs`, `signature.rs`, `namespace.rs` | Expr eval, f-string, callables, namespaces |
| `intern.rs`, `sorting.rs` | Interning & sort helpers |
| `object.rs`, `object_json.rs` | `MontyObject` (public), JSON bridge |
| `io.rs` | `PrintStream`, `PrintWriter` (how stdout/stderr are captured) |
| `os.rs` | Host-OS callbacks (`OsFunction`, `stat_result`, `dir_stat`, `file_stat`, `symlink_stat`) |
| `run.rs`, `run_progress.rs`, `repl.rs`, `args.rs`, `resource.rs` | Top-level drivers and public API: `MontyRun`, `MontyRepl`, `RunProgress`, `ResourceTracker`, `ResourceLimits` |

## Public API (what `monty-python` exposes)
- `MontyRun` — one-shot execution.
- `MontyRepl` — pause/resume interpreter with external callbacks.
- `RunProgress` / `ReplProgress` — yields `FunctionCall`, `NameLookup`, `OsCall`, `ResolveFutures` to the host, host fulfills and resumes.
- `MontyException` — typed exceptions with `CodeLoc` and `StackFrame`.
- `ResourceLimits` / `ResourceTracker` — memory, allocations, stack depth, wall time.
- FS: `MountTable`, `MountMode`, `OverlayState`, `Mount`.
- OS callbacks: `OsFunction`, `*_stat`.

## Critical security invariants (from reading the source)

> _From `crates/monty/src/fs/mod.rs`:_
> **"The monty runtime MUST NEVER read, write, or obtain any information about
> any file or directory outside the specific directory that is mounted."**
> Enforced by `path_security::resolve_path` via canonicalization, boundary
> checks, and symlink escape detection.

Derived invariants (our targets):
1. Without a mount, the interpreter must not reach any real host filesystem path.
2. No stdlib shim (os/sys/pathlib/asyncio/re/json/datetime/typing/math) may leak `/app/secret.txt` contents or any env var to the interpreter.
3. The external-function bridge may only return what the host chose to return; the interpreter cannot force the host to read something not in its signature.
4. Snapshot bytes are trusted data (produced by Monty) — but deserialization may still be a surface if hackmonty.com accepts externally-supplied snapshots (unlikely, must verify).
5. Heap aliasing invariants are so central that upstream has `compile_fail` tests for them (see `workspace.lints.rust.unexpected_cfgs`: `heap_reader_compile_fail_*`).

## Build info (captured)
- Monty submodule SHA: `4a942bb6ad9d4fe84a48a59fb87d671aea74e04f`
- Cargo features of interest:
  - `ref-count-return` — debug feature returning refcount info (testing only).
  - `ref-count-panic` — panic-on-drop-without-deref (testing only).
- Default workspace member: `monty-cli`.

## Per-subsystem deep dives (to fill)
See `MONTY_INTERNALS/`:
- `01_parser.md` · `02_compiler_bytecode.md` · `03_interpreter_vm.md`
- `04_object_model.md` · `05_memory_refcount.md` (heap aliasing is critical)
- `06_exceptions.md` · `07_async_runtime.md` · `08_stdlib_shims.md`
- `09_external_bridge.md` · `10_snapshot_resume.md` · `11_resource_limits.md`
- `12_ty_typechecker.md` · `13_pyo3_ffi.md` · `14_error_reporting.md`

## Immediate high-interest attack surfaces (from first pass)
1. **`fs/path_security.rs`** — symlink escape, canonicalization corner cases, `..` sequence handling, case-fold on macOS-style FS, Windows UNC if cross-platform.
2. **`modules/os.rs` + `os.rs`** — env var access paths (target is `SECRET`). If hackmonty.com supplies an `OsFunction` that passes anything, there's a bridge to inspect.
3. **`modules/json/` + jiter** — number parsing (arbitrary precision), deserialization gadgets, `__` dunder key handling.
4. **`modules/re.rs` + fancy-regex** — fancy-regex supports backrefs/lookaround; historical CVEs exist in its backtracker.
5. **`types/long_int.rs` + num-bigint** — allocation-limit interplay with big-int ops.
6. **`fstring.rs`** — f-string parsing edge cases passed to ruff's parser.
7. **`exception_private.rs` / error reporting** — tracebacks could leak host paths (Rust `file!()`).
8. **Snapshot / postcard deserialization** — if the HTTP wrapper accepts snapshot bytes at any endpoint (need to check Swagger/Redoc).
9. **Heap guards** — upstream already has extensive compile-fail tests; unlikely pure-API path exists, but FFI boundary at PyO3 might.
10. **`monty-python` PyO3 surface** — how Python-side callers pass strings, how exceptions cross the FFI boundary.

