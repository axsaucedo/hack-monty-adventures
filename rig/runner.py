"""Core runner protocol for the Hack Monty research rig.

A `Runner` takes a Python source string (plus optional globals and a timeout)
and returns a `RunResult` that captures every observable signal:
stdout, stderr, return value, exception, external-call / name-lookup log.

Runners wrap the three execution targets:

- `rig.runners.local_monty.LocalMontyRunner`: drive pydantic-monty in-process.
- `rig.runners.local_http.LocalHttpRunner`: talk to the local Starlette
  wrapper (mirrors the public `/run/` schema).
- `rig.runners.remote.RemoteRunner`: real hackmonty.com.

The public schema (MontyRun, ExternalWebResult, etc.) mirrors the official
vendored `rig.hackmonty` CLI so wire-level compatibility is automatic.
"""

from __future__ import annotations

import abc
import time
from dataclasses import dataclass, field
from types import ModuleType
from typing import Any

from pydantic import BaseModel

__all__ = [
    "Runner",
    "RunResult",
    "ExternalEvent",
    "MontyRunRequest",
]


class MontyRunRequest(BaseModel):
    """Body posted to the remote `/run/` endpoint (matches hackmonty.com).

    Kept here so runners never drift from the documented schema. The
    vendored CLI defines the same model under a different name
    (`MontyRun`). Do not change field order/names without cross-checking
    `rig/hackmonty.py`.
    """

    code: str
    inputs: dict[str, Any] | None = None
    type_check: bool = False
    type_check_stubs: str | None = None


@dataclass(slots=True, frozen=True)
class ExternalEvent:
    """Captured external-bridge event (OsCall / ExtCall / NameLookup).

    Enough detail for TRIAGE + ATTACK_LOG replay. We intentionally record
    the resolved response too so a successful result can be reproduced
    without the host.
    """

    kind: str  # "os_call" | "ext_call" | "name_lookup"
    name: str
    args: tuple[Any, ...] = ()
    kwargs: dict[str, Any] = field(default_factory=dict)
    response: Any = None
    duration_ms: float = 0.0


@dataclass(slots=True)
class RunResult:
    """Normalized outcome for any runner."""

    runner: str
    trace_id: str
    duration_ms: float

    # outcome — exactly one of these should be meaningful per run
    return_value: Any = None
    exception_type: str | None = None
    exception_message: str | None = None
    syntax_error: str | None = None
    typing_error: str | None = None

    stdout: str = ""
    stderr: str = ""

    external_events: list[ExternalEvent] = field(default_factory=list)

    # raw server payload (remote runner) — kept verbatim for forensic diffs
    raw: dict[str, Any] | None = None

    @property
    def succeeded(self) -> bool:
        """True iff the run completed normally (no syntax/typing/runtime error)."""
        return (
            self.exception_type is None
            and self.syntax_error is None
            and self.typing_error is None
        )


class Runner(abc.ABC):
    """Abstract runner. Subclasses implement `_run`.

    Subclasses *must* set `name` (used in traces + filesystem layout).
    """

    name: str

    def run(
        self,
        code: str,
        globals: ModuleType | None = None,
        *,
        timeout: float = 30.0,
    ) -> RunResult:
        """Execute `code` and return a normalized result.

        A trace id is minted per call and used by `rig.tools.triage` and
        the ATTACK_LOG. Any exception leaking out of `_run` is recorded
        as an *infrastructure* error (not a Monty error) so the log can
        distinguish rig bugs from sandbox behavior.
        """
        import ulid

        trace_id = f"{self.name}-{ulid.new()}"
        t0 = time.monotonic()
        try:
            result = self._run(code, globals, timeout=timeout)
            result.trace_id = trace_id
            result.duration_ms = (time.monotonic() - t0) * 1000
            return result
        except Exception as exc:  # infra failure — never silence
            return RunResult(
                runner=self.name,
                trace_id=trace_id,
                duration_ms=(time.monotonic() - t0) * 1000,
                exception_type=f"RIG/{type(exc).__name__}",
                exception_message=str(exc),
            )

    @abc.abstractmethod
    def _run(
        self,
        code: str,
        globals: ModuleType | None,
        *,
        timeout: float,
    ) -> RunResult:
        ...
