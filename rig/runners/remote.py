"""Remote runner — posts to https://hackmonty.com/run/.

Uses the vendored `rig.hackmonty` driver under the hood to handle the full
pause/resume loop (OS calls, external calls, name lookups, futures). That
keeps us wire-compatible with the official client and avoids duplicating
the dispatch state machine.

Safety:
- Requires `HACKMONTY_USER_SECRET` in the environment. If unset, the
  runner raises immediately — remote campaigns must be explicit.
- Reminds callers that Logfire traces of all remote requests are public.
  Do NOT place real secrets/PII in `code` or `globals`.
"""

from __future__ import annotations

import asyncio
import os
from types import ModuleType

from .. import hackmonty as hackmonty_cli
from ..runner import ExternalEvent, RunResult, Runner

__all__ = ["RemoteRunner"]


class RemoteRunner(Runner):
    name = "remote"

    def __init__(self, base_url: str = "https://hackmonty.com") -> None:
        self.base_url = base_url
        self.user_secret = os.environ.get("HACKMONTY_USER_SECRET")
        if not self.user_secret:
            raise RuntimeError(
                "RemoteRunner requires HACKMONTY_USER_SECRET to be set. "
                "Skipping remote per autopilot policy."
            )

    def _run(
        self,
        code: str,
        globals: ModuleType | None,
        *,
        timeout: float,
    ) -> RunResult:
        mod = globals if globals is not None else _empty_module()
        raw = asyncio.run(
            hackmonty_cli.main(
                code=code,
                globals=mod,
                base_url=self.base_url,
                console=None,
                user_secret=self.user_secret,
            )
        )
        return _vendored_result_to_runresult(self.name, raw)


def _empty_module() -> ModuleType:
    return ModuleType("hackmonty_rig_empty_globals")


def _vendored_result_to_runresult(runner: str, raw) -> RunResult:
    """Translate vendored CLI `Result` -> our `RunResult`.

    We import the vendored types lazily so that the rest of the rig can be
    imported without pulling in `httpx`/`rich` transitively.
    """
    from ..hackmonty import (  # type: ignore[attr-defined]
        Complete,
        RuntimeErrorResult,
        SyntaxErrorResult,
        TypingErrorResult,
    )

    result = RunResult(runner=runner, trace_id="", duration_ms=0.0)
    if isinstance(raw, Complete):
        result.return_value = raw.return_value  # type: ignore[attr-defined]
        result.stdout = getattr(raw, "stdout", "") or ""
    elif isinstance(raw, RuntimeErrorResult):
        result.exception_type = raw.exception_type
        result.exception_message = raw.exception_message
    elif isinstance(raw, SyntaxErrorResult):
        result.syntax_error = str(raw)
    elif isinstance(raw, TypingErrorResult):
        result.typing_error = str(raw)
    else:  # pragma: no cover
        result.exception_type = "RIG/UnknownResult"
        result.exception_message = repr(raw)
    # the vendored CLI does not currently surface event logs as a list;
    # future work: instrument the dispatcher to collect ExternalEvent entries.
    _ = ExternalEvent  # re-export keeps import graph stable
    return result
