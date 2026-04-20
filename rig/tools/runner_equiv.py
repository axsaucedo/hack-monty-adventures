"""runner_equiv — compare runners on a corpus, fail on divergence.

Used by tests/test_runners_equivalence.py. Given a list of Python
source strings, runs each through two runners and asserts equivalent
observable behavior (exception_type matches; stdout matches modulo
whitespace; external_events identical in shape).

Remote runner is never used here by default — equivalence is asserted
only between local_monty and local_http.
"""

from __future__ import annotations

from dataclasses import dataclass

from rig.runner import RunResult, Runner


@dataclass(slots=True, frozen=True)
class Divergence:
    code: str
    field: str
    a: object
    b: object


def compare(a: RunResult, b: RunResult) -> list[str]:
    out: list[str] = []
    if a.exception_type != b.exception_type:
        out.append(f"exception_type: {a.exception_type!r} != {b.exception_type!r}")
    norm = lambda s: "\n".join((s or "").rstrip().splitlines())
    if norm(a.stdout) != norm(b.stdout):
        out.append("stdout diff")
    if len(a.external_events) != len(b.external_events):
        out.append(
            f"external_events len: {len(a.external_events)} != {len(b.external_events)}"
        )
    return out


def equiv(a: Runner, b: Runner, corpus: list[str], *, timeout: float = 5.0) -> list[Divergence]:
    divs: list[Divergence] = []
    for code in corpus:
        ra = a.run(code, timeout=timeout)
        rb = b.run(code, timeout=timeout)
        for msg in compare(ra, rb):
            divs.append(Divergence(code=code, field=msg, a=ra, b=rb))
    return divs
