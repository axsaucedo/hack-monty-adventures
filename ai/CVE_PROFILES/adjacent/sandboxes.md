# Lua / JS eval sandboxes — pattern transfer

These are NOT Python sandboxes but the *escape patterns* transfer
closely to any "interpret attacker code in a trusted process".

## Lua — `lua_load` + `setfenv`-style sandboxes

Classic escapes, recurring over 15 years:

1. **`debug.getregistry`** — exposes the global state table even
   after `sandbox_env = {}` replacement. Transfer: any Monty
   introspection opcode that bypasses namespace scoping. 6.D.
2. **`string.dump` + `load`** — roundtrip produces bytecode that
   loads into a different env. Transfer: Monty snapshot load
   (10/10b) is exactly this shape. 6.G.
3. **Metatables on strings** — `("").__index = ...` hijacks every
   string method. Transfer: descriptor replacement on a built-in
   type; 6.C.

## JavaScript — `vm.runInNewContext` / `Function(...)`

1. **Shared Array buffers** — `SharedArrayBuffer` allows cross-context
   memory sharing. Transfer: Monty `bytes`/`bytearray` aliasing with
   external function return values. 6.O + 6.F.
2. **Prototype pollution** — `__proto__` on an attacker-built object
   walks back to the host prototype. Transfer: Monty MRO confusion
   when a user class declares an MRO that shadows a built-in. 6.C.
3. **`Error.captureStackTrace`** — stack frames expose absolute file
   paths. Transfer: Monty traceback formatting
   (`14_error_reporting.md`). 6.L / info-leak.

## Lesson summary

- **Introspection beats isolation**. Any API that lets the sandbox
  observe its own implementation details is a pre-escape gadget.
- **Roundtrip identity loss** is where sandboxes die. If `repr(obj)`
  produces a string that re-parses into a *different* object, the
  attacker has a primitive.
- **Shared mutable state across boundary** is the universal shape.

Each of these maps back to one of F-0004/F-0005/F-0006 already
documented, which increases the prior on snapshot forgery being
the most-promising vector.

## Replay PoCs (Monty-adapted)

Pattern-transfer probes from Lua/JS sandbox escape literature.

```python replay
# getattr chain for private attribute walk.
x = 1
for name in ("__class__", "__bases__", "__subclasses__"):
    x = getattr(x, name, None)
    print(type(x).__name__)
```

```python replay
# Frame-walking attempt (CPython-only API; Monty should NotImplemented).
import sys
print(sys._getframe(0).f_globals.get("SECRET"))
```
