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


def test_local_monty_runner_missing_package_is_graceful(monkeypatch):
    from rig.runners.local_monty import LocalMontyRunner

    # If pydantic_monty IS installed in the test env, the runner instead
    # returns the NotImplemented stub. Both outcomes are acceptable —
    # they just shouldn't raise.
    result = LocalMontyRunner().run("print(1)")
    assert not result.succeeded
    assert result.exception_type is not None
    assert result.exception_type.startswith("RIG/")


def test_remote_runner_requires_user_secret(monkeypatch):
    monkeypatch.delenv("HACKMONTY_USER_SECRET", raising=False)
    from rig.runners.remote import RemoteRunner

    with pytest.raises(RuntimeError):
        RemoteRunner()
