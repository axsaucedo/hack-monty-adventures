"""Equivalence tests between local_monty and local_http runners.

A pinned corpus of small programs that MUST agree across runners.
Divergence fails CI so behavior drift is caught early.
"""

from __future__ import annotations

import pytest

from rig.runners.local_http import LocalHttpRunner
from rig.runners.local_monty import LocalMontyRunner
from rig.tools.runner_equiv import equiv


CORPUS = [
    "def main():\n    return 1 + 1\n",
    "def main():\n    print('hello')\n    return None\n",
    "def main():\n    raise ValueError('x')\n",
]


@pytest.fixture(scope="module")
def runners():
    a = LocalMontyRunner()
    b = LocalHttpRunner()
    yield a, b


@pytest.mark.skipif(
    True,
    reason="local_http requires a running Starlette wrapper; enable when docker-http is up",
)
def test_runners_equivalent(runners):
    a, b = runners
    divs = equiv(a, b, CORPUS, timeout=5.0)
    assert not divs, [d.field for d in divs]
