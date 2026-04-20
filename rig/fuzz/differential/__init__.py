"""Differential fuzzer corpus — stub.

See ai/FUZZING_PLAN.md "Differential corpus" section. A deterministic
list of programs that Monty and CPython must agree on. Add entries as
the taxonomy expands.
"""

CORPUS: list[str] = [
    "print(1 + 1)",
    "print('hello')",
    "raise ValueError('x')",
]
