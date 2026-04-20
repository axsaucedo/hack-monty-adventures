"""Local in-process runner using the `pydantic-monty` wheel.

This runner is the workhorse for fast iteration: it never touches the
network and does not need the Starlette wrapper.

Implementation plan:
- Lazy-import `pydantic_monty` so the rig is importable even when the wheel
  isn't installed yet (e.g. during initial bootstrap).
- Build a `MontyRepl` (or `Monty` one-shot) with the caller-supplied
  globals module wired as external functions, os-callback, and
  name-lookup source.
- Collect every OsCall / ExtCall / NameLookup into `ExternalEvent`s.

The exact API of pydantic-monty is still being mapped (see
`MONTY_INTERNALS/09_external_bridge.md`) — treat this runner as
**minimum viable** and extend as internals stabilise.
"""

from __future__ import annotations

from types import ModuleType

from ..runner import RunResult, Runner

__all__ = ["LocalMontyRunner"]


class LocalMontyRunner(Runner):
    name = "local_monty"

    def _run(
        self,
        code: str,
        globals: ModuleType | None,
        *,
        timeout: float,
    ) -> RunResult:
        try:
            import pydantic_monty as pm  # noqa: F401
        except ImportError as exc:
            return RunResult(
                runner=self.name,
                trace_id="",
                duration_ms=0.0,
                exception_type="RIG/NotInstalled",
                exception_message=(
                    "pydantic-monty is not installed in this environment. "
                    "Run `uv sync` or `pip install pydantic-monty`. "
                    f"Original error: {exc!r}"
                ),
            )

        # TODO(p6): drive a real Monty instance here once the API surface
        # is mapped. For now return a rig-level NotImplemented marker so
        # downstream code sees a stable outcome.
        return RunResult(
            runner=self.name,
            trace_id="",
            duration_ms=0.0,
            exception_type="RIG/NotImplemented",
            exception_message=(
                "LocalMontyRunner is scaffolded but not yet wired to "
                "pydantic_monty.PyMonty/PyMontyRepl. Tracked by p2-external-bridge."
            ),
        )
