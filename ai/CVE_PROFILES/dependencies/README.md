# CVE_PROFILES/dependencies/

One profile per direct Python/Rust dependency we care about. Each
captures: pinned version, active CVEs, transfer-learning notes, and
applicability verdict.

Snapshot date: see individual files (each carries its own timestamp).

## Clean-slate summary (as of snapshot date)

- `pip-audit`: "No known vulnerabilities found" across full env
  (hack-monty-rig skipped — local package not on PyPI).
- `cargo audit` (previous run, see tmp/cargo_audit.json):
  - RUSTSEC-2026-0013 (pyo3 type confusion) — requires `abi3`; not enabled.
  - RUSTSEC-2026-0009 (time RFC2822 DoS) — DoS out-of-scope.
  - RUSTSEC-2026-0097 (rand custom-logger unsoundness) — N/A.

## Pinned versions

| Package | Version |
|---|---|
| pydantic-monty | 0.0.16 |
| pydantic | 2.13.3 |
| pydantic_core | 2.46.3 |
| starlette | 1.0.0 |
| uvicorn | 0.44.0 |
| fastapi | 0.136.0 |
| anyio | 4.13.0 |
| h11 | 0.16.0 |
| httptools | 0.7.1 |
| httpx | 0.28.1 |
