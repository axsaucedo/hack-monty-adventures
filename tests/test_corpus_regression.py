"""Corpus regression tests.

Pinned Python programs with pinned expected outputs/exception types.
Any drift = a notable finding (bug or semantics change). Runs against
local_monty only so it's fast and deterministic.
"""

from __future__ import annotations

import pytest

from rig.runners.local_monty import LocalMontyRunner


@pytest.fixture(scope="module")
def runner():
    return LocalMontyRunner()


CASES = [
    ("stdout-hello", "print('ok')", {"stdout": "ok\n"}),
    ("zero-div", "1/0", {"exception_type": "ZeroDivisionError"}),
    ("value-error", "raise ValueError('nope')", {"exception_type": "ValueError"}),
]


@pytest.mark.parametrize("name,code,expect", CASES, ids=[c[0] for c in CASES])
def test_corpus(runner, name, code, expect):
    result = runner.run(code, timeout=5.0)
    if result.exception_type and result.exception_type.startswith("RIG/"):
        pytest.skip("pydantic-monty not installed in this env")
    for k, v in expect.items():
        assert getattr(result, k) == v, f"{name}: {k}={getattr(result, k)!r} != {v!r}"
