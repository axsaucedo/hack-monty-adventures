# CVE Research — Index

_Status: stub. Populated across Phase 4. One profile per advisory lives under
`CVE_PROFILES/`._

## Scanners to run
- `cargo audit` on `monty/` (Rust)
- `pip-audit` on rig venv (Python)
- `osv-scanner` on the repo root
- GitHub Security Advisories sweep per in-scope package

## In-scope packages
- pydantic/monty (direct)
- PyO3
- pydantic / pydantic-core
- Starlette / Uvicorn / FastAPI / AnyIO / h11 / httptools
- Logfire SDK + OTel exporter
- astral `ty` typechecker
- Rust stdlib (indirect)

## Adjacent-interpreter CVE corpus (for transfer learning)
- CPython historic sandbox, `re`, `json`, `pickle`, `ctypes` bugs
- RustPython
- MicroPython / CircuitPython
- Pyodide / Emscripten Python
- Skulpt, Brython, Starlark, GraalPy
- PyPy (semantics-edge bugs only)
- Lua / JS eval sandbox escapes (pattern transfer)

## Scan results (Rust side)

Full `cargo audit` output: `tmp/cargo_audit.txt`. Summary of the scan against
the pinned `Cargo.lock` (419 crates):

### Vulnerabilities (2)

| ID | Crate | Version | Class | Profile |
|---|---|---|---|---|
| RUSTSEC-2026-0013 (GHSA-47qc-857f-7w7f) | pyo3 | 0.28.0 | memory-corruption / type confusion | [CVE_PROFILES/RUSTSEC-2026-0013_pyo3_type_confusion.md](CVE_PROFILES/RUSTSEC-2026-0013_pyo3_type_confusion.md) |
| RUSTSEC-2026-0009 | time | 0.3.44 | DoS (stack exhaustion) | out-of-scope (bounty forbids DoS) |

### Warnings — unmaintained / yanked (tracked, not actionable)

- `atomic-polyfill 1.0.3` (RUSTSEC-2023-0089) — unmaintained.
- `unic-char-property` / `unic-char-range` / `unic-common` / `unic-ucd-category` / `unic-ucd-version` — unmaintained family (RUSTSEC-2025-{0081,0075,0080,0094,0098}).
- `rand 0.8.5` / `rand 0.9.2` (RUSTSEC-2026-0097) — unsound w/ custom logger; not a sandbox-escape vector on its own.
- `pyo3 0.28.0` — yanked (distinct from the 0-day above; tracks the same fix window).

### Scan results (Python side)

_Pending. Run `pip-audit -s osv` against `pyproject.toml` and record here._

## Index of profiles

| File | Title |
|---|---|
| [RUSTSEC-2026-0013_pyo3_type_confusion.md](CVE_PROFILES/RUSTSEC-2026-0013_pyo3_type_confusion.md) | pyo3 native-subclass type confusion (abi3 py3.12+) |

