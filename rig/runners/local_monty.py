"""Local in-process runner using the `pydantic-monty` wheel.

This runner is the workhorse for fast iteration: it never touches the
network and does not need the Starlette wrapper. We drive `Monty.run_async`
directly inside a fresh asyncio loop and normalize every observable
signal (stdout, return value, syntax/typing/runtime errors, external calls)
into a `RunResult`.

Design notes:

- Lazy import of `pydantic_monty` keeps the rig importable on hosts where
  the wheel isn't built yet (e.g. during initial bootstrap).
- A default `OSAccess` (empty FS, empty environ) is supplied when the
  caller does not wire one, because otherwise **every** `os.*` /
  `pathlib.Path` call raises `NotImplementedError: OS function '...'`,
  which hides the actual sandbox behavior we want to probe.
- External functions pulled off `globals.EXTERNAL_FUNCTIONS` (if present)
  are wrapped so every call is logged as an `ExternalEvent`.
- Timeouts use `asyncio.wait_for` — Monty itself has `ResourceLimits` for
  deterministic CPU caps; we keep both belts and braces.
"""

from __future__ import annotations

import asyncio
import threading
import time
from types import ModuleType
from typing import Any

from ..runner import ExternalEvent, RunResult, Runner

__all__ = ["LocalMontyRunner"]


def _run_factory_with_timeout(factory, timeout: float) -> Any:
    """Invoke *factory* (a no-arg callable returning a coroutine) in a worker
    thread with its own event loop, bounded by *timeout*.

    We take a *factory* rather than a coroutine because `Monty.run_async`
    reaches for `asyncio.get_running_loop()` at call time, so the coroutine
    must be constructed inside the worker's loop, not on the calling thread.
    """
    result: dict[str, Any] = {}

    def _target() -> None:
        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)

            async def _driver():
                coro = factory()
                return await asyncio.wait_for(coro, timeout=timeout)

            result["value"] = loop.run_until_complete(_driver())
        except BaseException as exc:
            result["error"] = exc
        finally:
            try:
                loop.run_until_complete(loop.shutdown_asyncgens())
            except Exception:
                pass
            loop.close()
            asyncio.set_event_loop(None)

    t = threading.Thread(target=_target, daemon=True, name="monty-runner")
    t.start()
    t.join(timeout=timeout + 5)
    if t.is_alive():
        raise TimeoutError(f"LocalMontyRunner exceeded {timeout}s (thread still alive)")
    if "error" in result:
        raise result["error"]
    return result.get("value")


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
            import pydantic_monty as pm
        except ImportError as exc:
            return RunResult(
                runner=self.name,
                trace_id="",
                duration_ms=0.0,
                exception_type="RIG/NotInstalled",
                exception_message=(
                    "pydantic-monty is not installed. Run `uv sync` or "
                    f"`uv pip install pydantic-monty`. Original: {exc!r}"
                ),
            )

        t0 = time.monotonic()
        events: list[ExternalEvent] = []

        def _wrap_external(kind: str, name: str, fn: Any) -> Any:
            def _inner(*args: Any, **kwargs: Any) -> Any:
                t_call = time.monotonic()
                try:
                    resp = fn(*args, **kwargs)
                except Exception as exc:
                    events.append(
                        ExternalEvent(
                            kind=kind,
                            name=name,
                            args=tuple(args),
                            kwargs=dict(kwargs),
                            response=f"<raised {type(exc).__name__}: {exc}>",
                            duration_ms=(time.monotonic() - t_call) * 1000,
                        )
                    )
                    raise
                events.append(
                    ExternalEvent(
                        kind=kind,
                        name=name,
                        args=tuple(args),
                        kwargs=dict(kwargs),
                        response=resp,
                        duration_ms=(time.monotonic() - t_call) * 1000,
                    )
                )
                return resp

            _inner.__name__ = getattr(fn, "__name__", name)
            return _inner

        external_functions: dict[str, Any] | None = None
        os_access: Any = None
        environ: dict[str, str] | None = None
        if globals is not None:
            raw_ext = getattr(globals, "EXTERNAL_FUNCTIONS", None)
            if isinstance(raw_ext, dict):
                external_functions = {
                    n: _wrap_external("ext_call", n, f) for n, f in raw_ext.items()
                }
            os_access = getattr(globals, "OS_ACCESS", None)
            environ = getattr(globals, "ENVIRON", None)

        if os_access is None:
            os_access = pm.OSAccess(environ=environ or {})

        # 1. Compile-time errors surface from the constructor.
        try:
            monty = pm.Monty(code)
        except pm.MontySyntaxError as exc:
            return RunResult(
                runner=self.name,
                trace_id="",
                duration_ms=(time.monotonic() - t0) * 1000,
                syntax_error=str(exc),
                external_events=events,
            )
        except pm.MontyTypingError as exc:
            return RunResult(
                runner=self.name,
                trace_id="",
                duration_ms=(time.monotonic() - t0) * 1000,
                typing_error=str(exc),
                external_events=events,
            )

        stream = pm.CollectString()

        def _factory():
            return monty.run_async(
                print_callback=stream,
                external_functions=external_functions,
                os=os_access,
            )

        try:
            return_value = _run_factory_with_timeout(_factory, timeout=timeout)
        except pm.MontySyntaxError as exc:
            return RunResult(
                runner=self.name,
                trace_id="",
                duration_ms=(time.monotonic() - t0) * 1000,
                syntax_error=str(exc),
                stdout=stream.output,
                external_events=events,
            )
        except pm.MontyTypingError as exc:
            return RunResult(
                runner=self.name,
                trace_id="",
                duration_ms=(time.monotonic() - t0) * 1000,
                typing_error=str(exc),
                stdout=stream.output,
                external_events=events,
            )
        except pm.MontyRuntimeError as exc:
            msg = str(exc)
            exc_type = "MontyRuntimeError"
            if ":" in msg:
                head, _, rest = msg.partition(":")
                if head and " " not in head:
                    exc_type = head
                    msg = rest.lstrip()
            return RunResult(
                runner=self.name,
                trace_id="",
                duration_ms=(time.monotonic() - t0) * 1000,
                exception_type=exc_type,
                exception_message=msg,
                stdout=stream.output,
                external_events=events,
            )
        except TimeoutError as exc:
            return RunResult(
                runner=self.name,
                trace_id="",
                duration_ms=(time.monotonic() - t0) * 1000,
                exception_type="RIG/Timeout",
                exception_message=str(exc),
                stdout=stream.output,
                external_events=events,
            )

        return RunResult(
            runner=self.name,
            trace_id="",
            duration_ms=(time.monotonic() - t0) * 1000,
            return_value=return_value,
            stdout=stream.output,
            external_events=events,
        )
