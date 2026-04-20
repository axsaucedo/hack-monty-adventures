# Adjacent-interpreter CVE corpus

For **transfer learning**: Monty's novelty is a Rust-backed Python
sandbox, so bug *patterns* from other sandboxed-Python projects map
here with careful translation. For each ecosystem we list the
historical bugs, extract the invariant they violated, and note
whether the Monty equivalent is plausibly reachable.

We do **not** claim these are live in Monty. We claim: if a probe
ever walks into one of these patterns, escalate fast.

Source references are given as CVE IDs (CPython), bug tracker
URLs, and CHANGELOG entries.

| Ecosystem | File |
|---|---|
| CPython (stdlib + `eval` sandbox history) | [cpython.md](cpython.md) |
| RustPython | [rustpython.md](rustpython.md) |
| MicroPython / CircuitPython | [micropython.md](micropython.md) |
| Pyodide / Emscripten Python | [pyodide.md](pyodide.md) |
| Skulpt / Brython / Starlark / GraalPy / PyPy | [others.md](others.md) |
| Lua / JS eval sandbox escapes (pattern transfer) | [sandboxes.md](sandboxes.md) |

Each file covers:

1. **Landmark bugs** — 3–6 representative CVEs or tracker links.
2. **Invariant pattern** — what was violated in abstract terms.
3. **Monty equivalent** — the feature / file / function most likely
   to exhibit the same pattern, with campaign binding (`6.X`).
