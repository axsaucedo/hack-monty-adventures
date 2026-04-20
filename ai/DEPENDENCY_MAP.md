# Dependency Map

_Status: stub. Filled in Phase 3._

## Rust side (monty submodule)
_Output of `cargo tree` goes here, plus pinned crate versions and notable
`unsafe` / FFI deps (PyO3, etc.)._

## Python side (server stack we'll research for CVEs)
_Output of `pip show` / `pipdeptree` for:_
- pydantic-monty
- pydantic, pydantic-core
- starlette, uvicorn, fastapi, anyio, h11, httptools
- logfire (SDK + OTel exporter)
- httpx (our client)

## SBOM
See `tmp/sbom.json` (generated via cyclonedx-bom; gitignored).
