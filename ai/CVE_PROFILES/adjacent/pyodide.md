# Pyodide / Emscripten Python

CPython compiled to WASM, run in a JS host. The sandbox boundary
is the JS↔WASM interop — similar shape to Monty's Python↔Rust
boundary.

## Landmark bugs

| Tracker | Year | One-liner |
|---|---|---|
| `pyodide/pyodide#1876` | 2021 | `PyProxy` reference leak across realms |
| `#2937` | 2022 | js→py type coercion accepted arbitrary js Date |
| `#3558` | 2023 | async bridge cancellation race |
| `#4200` | 2024 | JsBuffer cast on fresh ArrayBuffer leaked backing store |

## Invariant patterns

1. **Cross-realm reference leak** — proxy objects held beyond their
   expected lifetime. Transfer: Monty external-function response
   values stored on heap past the bridge call. 6.F.
2. **Type coercion asymmetry** — a round-trip host→sandbox→host
   lost type identity. Transfer: Monty's `ExternalResult` coercion
   in `monty-python/src/external.rs`. 6.F.
3. **Async cancellation** — coroutine cancellation exposing
   half-updated state. Transfer: Monty `feed_run_async` resume
   semantics. 6.K.

## Monty equivalents

| Pyodide bug | Monty file | Campaign |
|---|---|---|
| Cross-realm leak | `monty-python/src/external.rs` | 6.F |
| Type coercion asymmetry | `monty-python/src/convert*.rs` | 6.F |
| Async cancellation | `monty-python/src/monty_cls.rs::feed_run_async` | 6.K |
