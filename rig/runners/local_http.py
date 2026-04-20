"""Local HTTP wrapper — a Starlette app that mimics the documented
`/run/` schema from hackmonty.com. Bound to loopback only by compose.

Purpose:
- A parity target for the rig. Any attack that passes locally here should
  produce the same wire behavior as the remote endpoint.
- Lets us iterate on wire-level edge cases (headers, content-type,
  gzip, slow-loris avoidance, Pydantic validation errors) without
  touching production.

Implementation status:
- **Minimal**: accepts `MontyRunRequest` and returns a stub
  `RuntimeErrorResult` saying the wrapper is incomplete. Enough to verify
  the schema + uvicorn container work; real behavior lands once
  `LocalMontyRunner` is wired to pydantic-monty.
"""

from __future__ import annotations

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from ..runner import MontyRunRequest

__all__ = ["app", "LocalHttpRunner"]


async def _run(request: Request) -> JSONResponse:
    body = await request.json()
    # Validate in the same shape the real server does (Pydantic TypeAdapter):
    req = MontyRunRequest.model_validate(body)
    return JSONResponse(
        {
            "type": "runtime_error",
            "exception_type": "RIG/NotImplemented",
            "exception_message": (
                "LocalHttp wrapper received code but LocalMontyRunner is "
                "not yet wired to pydantic-monty. "
                f"(code_len={len(req.code)}, inputs={bool(req.inputs)})"
            ),
        }
    )


async def _healthz(_: Request) -> JSONResponse:
    return JSONResponse({"ok": True})


app = Starlette(
    debug=False,
    routes=[
        Route("/run/", _run, methods=["POST"]),
        Route("/healthz", _healthz, methods=["GET"]),
    ],
)


# A runner for symmetry — not used until the wrapper does real work.
from ..runner import RunResult, Runner  # noqa: E402


class LocalHttpRunner(Runner):
    name = "local_http"

    def __init__(self, base_url: str = "http://127.0.0.1:8787") -> None:
        self.base_url = base_url

    def _run(self, code, globals, *, timeout):  # noqa: A002 (shadowing fine in abstract)
        import httpx

        r = httpx.post(
            f"{self.base_url}/run/",
            json=MontyRunRequest(code=code).model_dump(mode="json"),
            timeout=timeout,
        )
        r.raise_for_status()
        body = r.json()
        return RunResult(
            runner=self.name,
            trace_id="",
            duration_ms=0.0,
            return_value=body.get("return_value"),
            exception_type=body.get("exception_type"),
            exception_message=body.get("exception_message"),
            raw=body,
        )
