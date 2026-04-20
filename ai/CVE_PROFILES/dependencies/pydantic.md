# pydantic / pydantic-core advisories

Pinned: pydantic 2.13.3, pydantic_core 2.46.3.

## GHSA / OSV sweep

- No OPEN advisories against 2.13.x at snapshot date (pip-audit clean).
- Historic (informational): GHSA-mr82-8j83-vxmv (pydantic < 1.10.13 email
  regex DoS) — not applicable, DoS and fixed.
- Historic: pydantic-core 2.x validators had multiple early release
  misvalidation bugs; all fixed before 2.13.

## Applicability to Monty escape

pydantic runs on the host Starlette wrapper, not inside Monty. It
validates the incoming `/run/` request body. Interesting surfaces:

- `MontyRunRequest.type_check_stubs: str | None` — attacker-controlled.
- `inputs: dict[str, Any] | None` — attacker controlled; typed Any so
  no validation.
- No known bypass of pydantic type coercion would grant sandbox escape;
  the wire-level attacker already fully controls the request body.

## Verdict

No finding. Keep watching advisories; re-run `pip-audit` at every
autopilot checkpoint (cheap).
