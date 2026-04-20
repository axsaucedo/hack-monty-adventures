# CVE → attack-taxonomy map

Maps every CVE / tracker link in this directory to the Monty
campaign(s) it informs. Quick scanning for "is a probe for this
pattern already planned?"

| Adjacent bug | Monty campaign | Hypothesis |
|---|---|---|
| urllib.parse whitespace bypass | 6.A | (none filed) |
| CPython json numeric edges | 6.E.6 | (none filed) |
| CPython pickle gadget chain | 6.G | H-SNAP-1/3/4 |
| CPython `re` state bugs | 6.E.4 | (none filed) |
| CPython finalizer leaks | 6.G, 6.L | H-SNAP-2 |
| RustPython descriptor panic | 6.C | (none filed) |
| RustPython deepcopy SO | 6.G | H-SNAP-4 via `MontyObject::Cycle` (F-0005) |
| RustPython iterator invalidation | 6.C | (none filed) |
| MicroPython int promotion | 6.N | (none filed) |
| MicroPython slice OOB | 6.O | (none filed) |
| MicroPython FS traversal | 6.E.1 | H-FS-1 |
| Pyodide cross-realm leak | 6.F | H-EXT-1 |
| Pyodide type coercion | 6.F | (none filed) |
| Pyodide async cancel race | 6.K | (none filed) |
| Skulpt descriptor | 6.C | (none filed) |
| Brython `__import__` | 6.M | partially refuted (D-0004) |
| Starlark repr ptr leak | 6.O | F-0005 / H-SNAP-4 downstream |
| PyPy frame introspection | 6.D | (none filed) |
| Lua `debug.getregistry` | 6.D | (none filed) |
| Lua `string.dump` roundtrip | 6.G | H-SNAP-1 (top lead) |
| Lua metatables-on-strings | 6.C | (none filed) |
| JS SharedArrayBuffer | 6.O + 6.F | (none filed) |
| JS prototype pollution | 6.C | (none filed) |
| JS stack-trace path leak | 6.L | (none filed) |

Gaps (patterns without an active hypothesis) are candidate seeds
for the next HYPOTHESES.md refresh.
