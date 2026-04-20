# Attack Taxonomy

Family tree of attack classes. Each family has a numbered campaign directory
under `rig/attacks/` and contributes entries to `HYPOTHESES.md`. Entries here
are **classes** of attacks, not specific PoCs.

## 6.A Parser / lexer edge cases
Exotic literals, PEP 3131 identifiers, f-string nesting, line continuation, BOM,
NUL bytes, CRLF, deeply nested expressions, Unicode confusables.

## 6.B Compiler / bytecode anomalies
Constant folding overflow, peephole edge cases, dead-code elimination side
effects, opcode-sequence invariants.

## 6.C Object model / dunder abuse
`__class__` swaps, descriptor games, `__subclasses__()` walks, MRO confusion,
duck-typing-based type confusion.

## 6.D Introspection / frame
`sys._getframe`-like equivalents, traceback walking, local/global dict mutation,
closure cell tampering.

## 6.E Stdlib shim escape
- 6.E.1 `os` — any path reaching real FS
- 6.E.2 `sys` — argv / modules / executable real-process leaks
- 6.E.3 `asyncio` — loop/task cross-pollination, run_in_executor analog
- 6.E.4 `re` — engine memory bugs, backref edges (no catastrophic-regex DoS)
- 6.E.5 `datetime` — tzdata / tz database path leakage
- 6.E.6 `json` — deserialization gadgets, reviver hooks, numeric edges
- 6.E.7 `typing` — metaclass-ish tricks once classes land

## 6.F External function bridge
Poisoned globals, re-entrance, type-coerce asymmetry, exception smuggling
through host boundary, serialization round-trip identity loss.

## 6.G Snapshot / resume
Hand-crafted snapshot bytes → deserialize → state confusion; version downgrade;
aliasing via shared object ids.

## 6.H Resource-limit edge
Boundary-crossing state flips (e.g. allocation refused mid-object leaves
half-initialized state). Explicitly not DoS.

## 6.I `ty` typechecker interaction
Does type info influence dispatch or codegen in any observable way?

## 6.J PyO3 / FFI
Panic triggers, lifetime UB hypothesis tests, GIL assumption violations via
async boundaries.

## 6.K Async / coroutine gadgets
Cross-task leakage, cancellation races, generator `.throw`/`.close` smuggling.

## 6.L Exception machinery
`__context__`/`__cause__` chains, finalizer ordering, exception-group handling.

## 6.M Import / name resolution
Implicit shim imports, name aliasing between shim and user namespace.

## 6.N Numeric
Big-int boundaries, float NaN payload bits, Decimal/Fraction edges.

## 6.O Strings / bytes
Surrogate pairs, non-UTF-8 paths, encoding shim bugs, bytes mutation aliasing.

## 6.P Logfire side-channel (observe-only)
Observe trace divergence; never exfiltrate secrets via traces.

## 6.Q HTTP wrapper (local_http only; remote FastAPI is closed source)
Accept/body-parser anomalies, Pydantic validation edges — tested against our
local Starlette wrapper only.
