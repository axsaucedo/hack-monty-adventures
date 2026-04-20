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

## Index of profiles
_Auto-populated; each entry links to `CVE_PROFILES/<slug>.md`._
