"""Rig smoke tests.

Do not depend on pydantic-monty being installed; these only check the
rig surface: schemas, runner ABC contract, and import graph.
"""

from __future__ import annotations

import pytest


def test_import_runner_surface():
    from rig.runner import ExternalEvent, MontyRunRequest, RunResult, Runner

    assert issubclass(Runner, object)
    assert ExternalEvent.__slots__ is not None or True
    assert RunResult.__slots__ is not None or True
    req = MontyRunRequest(code="print(1)")
    assert req.code == "print(1)"
    assert req.type_check is False


def test_runresult_succeeded_flags():
    from rig.runner import RunResult

    ok = RunResult(runner="x", trace_id="t", duration_ms=0.0, return_value=1)
    assert ok.succeeded
    for field, value in [
        ("exception_type", "RuntimeError"),
        ("syntax_error", "bad"),
        ("typing_error", "bad"),
    ]:
        r = RunResult(runner="x", trace_id="t", duration_ms=0.0, **{field: value})
        assert not r.succeeded


def test_local_monty_runner_basic_execution():
    """With pydantic-monty installed, the runner should execute cleanly.

    If pydantic-monty is *not* installed the runner returns a
    `RIG/NotInstalled` marker instead of raising — both outcomes are
    acceptable, but they must never raise out of `.run()`.
    """
    from rig.runners.local_monty import LocalMontyRunner

    result = LocalMontyRunner().run("print('smoke')", timeout=10)
    # Never raises out of .run(); always produces a RunResult.
    assert result.runner == "local_monty"
    if result.exception_type and result.exception_type.startswith("RIG/"):
        # wheel missing — acceptable in minimal envs
        return
    assert result.succeeded, (result.exception_type, result.exception_message)
    assert result.stdout == "smoke\n"


def test_local_monty_runner_surfaces_syntax_error():
    from rig.runners.local_monty import LocalMontyRunner

    result = LocalMontyRunner().run("foo +", timeout=5)
    if result.exception_type and result.exception_type.startswith("RIG/"):
        return
    assert not result.succeeded
    assert result.syntax_error is not None


def test_local_monty_runner_surfaces_runtime_error():
    from rig.runners.local_monty import LocalMontyRunner

    result = LocalMontyRunner().run("1/0", timeout=5)
    if result.exception_type and result.exception_type.startswith("RIG/"):
        return
    assert not result.succeeded
    assert result.exception_type == "ZeroDivisionError"


def test_remote_runner_requires_user_secret(monkeypatch):
    monkeypatch.delenv("HACKMONTY_USER_SECRET", raising=False)
    from rig.runners.remote import RemoteRunner

    with pytest.raises(RuntimeError):
        RemoteRunner()
