# Rig Architecture

_Status: stub. Completed in Phase 6._

## Runner contract
Every runner implements:
```python
class Runner(ABC):
    name: str
    def run(self, code: str, globals: dict | None = None, *, timeout: float) -> RunResult: ...
```

`RunResult` fields:
- stdout, stderr
- return_value (if any)
- exception_type, exception_message
- external_calls: list[Call]
- trace_id (ULID-ish)
- runner (name)
- duration_ms
- snapshot_bytes_in, snapshot_bytes_out (where applicable)

Traces persist as JSON at `tmp/traces/<runner>/<trace_id>.json`.

## Runners
- `local_monty` — drive `pydantic-monty` wheel directly.
- `local_http` — Starlette app mirroring `POST /run/`; wraps `local_monty`.
- `remote` — HTTP client targeting `https://hackmonty.com/run/` with
  `User:` header derived from `HACKMONTY_USER_SECRET` env var.

## Manual iteration
- `just attack N=042 RUNNER=local_monty`
- `just replay TRACE=<id>`
- `just runner-equiv` (runs corpus across local_monty vs local_http)

## Docker
All runners and the fuzzer have Dockerfiles; see `ai/DOCKER_PLAYBOOK.md`.
