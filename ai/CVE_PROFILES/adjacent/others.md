# Skulpt / Brython / Starlark / GraalPy / PyPy

All attempt Python-in-another-host. Included for pattern coverage.

## Skulpt (Python in JS)
- Descriptor protocol gaps — methods treated as bound where they shouldn't be. 6.C.

## Brython (Python in JS, different impl)
- `__import__` path walks the host JS module graph. Transfer: Monty
  `importlib` shim; 6.M. (Note: Monty does not expose `builtins`, D-0004.)

## Starlark (google/bazel, Python-like)
- Deterministic-by-design: mutable globals are forbidden, set/dict
  have frozen hashes. Bugs here are **failures of determinism** —
  e.g. order-sensitive iteration leaking internal pointer addresses.
  Transfer: Monty `print(repr(obj))` historically exposed
  pointer-like ids → check `MontyObject::Repr` output (F-0005 already
  tracks Repr deserialization gap).

## GraalPy
- Polyglot bridges to Java / JS. Bugs are at the interop frontier.
  Transfer: same-shape PyO3↔Rust frontier (13_pyo3_ffi.md).

## PyPy (semantics-edge)
- Historically: `sys._getframe` behaved subtly differently. Transfer:
  Monty does not expose `sys._getframe`; confirm in 6.D.

## Monty equivalents

| Lesson | File | Campaign |
|---|---|---|
| Descriptor bound/unbound confusion | `vm/*`, `monty_cls.rs` | 6.C |
| `__import__` graph walk | `monty/src/stdlib/importlib.rs` | 6.M |
| `repr()` leaks pointer bits | `object.rs::Repr` | 6.O / F-0005 |
| Frame introspection | `vm/frame.rs` | 6.D |
