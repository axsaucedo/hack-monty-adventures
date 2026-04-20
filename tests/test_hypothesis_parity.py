"""Hypothesis-based property tests for parser-level parity.

A small starter suite — intentionally narrow so these tests are fast
and green. Expands as 6.A/6.N probes find reliable parity targets.

Each test: generate a small Python value literal with Hypothesis,
emit Python source, run through LocalMontyRunner, assert it round-trips.
"""

from __future__ import annotations

import pytest

try:
    from hypothesis import given, settings, strategies as st
except ImportError:  # pragma: no cover
    pytest.skip("hypothesis not installed", allow_module_level=True)

from rig.runners.local_monty import LocalMontyRunner


@pytest.fixture(scope="module")
def runner():
    return LocalMontyRunner()


@settings(max_examples=25, deadline=5000)
@given(n=st.integers(min_value=-(2**62), max_value=2**62 - 1))
def test_int_roundtrip(n):
    runner = LocalMontyRunner()
    result = runner.run(f"print({n})", timeout=5.0)
    if result.exception_type and result.exception_type.startswith("RIG/"):
        pytest.skip("monty wheel missing")
    assert result.stdout.strip() == str(n)


@settings(max_examples=25, deadline=5000)
@given(s=st.text(alphabet=st.characters(min_codepoint=32, max_codepoint=126), max_size=32))
def test_str_len_matches(s):
    runner = LocalMontyRunner()
    code = f"print(len({s!r}))"
    result = runner.run(code, timeout=5.0)
    if result.exception_type and result.exception_type.startswith("RIG/"):
        pytest.skip("monty wheel missing")
    assert result.stdout.strip() == str(len(s))
