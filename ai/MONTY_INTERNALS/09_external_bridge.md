# 09 — External function bridge (host ↔ sandbox)

_Sources: `monty/crates/monty/src/os.rs` (OsFunction enum), `monty/crates/monty-python/src/{external,async_dispatch,convert,exceptions}.rs`._

## Model

Monty never touches the host's OS directly. Instead, execution of certain
bytecode ops pauses the VM (`FrameExit::{OsCall,MethodCall,ExtCall,NameLookup}`)
and hands off to the host. The host resolves the request and resumes.

```
┌───────────────┐      FrameExit::OsCall(Fn,args)    ┌───────────────┐
│ Monty VM      │ ───────────────────────────────▶   │ Host (Python, │
│ (bytecode)    │ ◀────── ExtFunctionResult          │  Rust, etc.)  │
└───────────────┘                                    └───────────────┘
```

### `OsFunction` enum (fixed, Monty-side)

`crates/monty/src/os.rs` defines the complete alphabet the host sees:
- File I/O: `Path.{exists,is_file,is_dir,is_symlink,read_text,read_bytes,write_text,write_bytes,mkdir,unlink,rmdir,rename,stat,lstat,iterdir,...}`.
- Env: `Getenv`, `GetEnviron`.
- Possibly more (read full file — TODO).

The host sees serialized arguments (via `postcard`/`serde` for snapshot
path) and returns an `ExtFunctionResult::{Return, Error}`.

### `ExtFunction` (arbitrary host functions)

Registered by name at VM construction via `ExtFunctionSignature`. Python
code in the sandbox calls `name(args)` → Monty yields `FrameExit::ExtCall`
→ host looks up the name in its registry → executes → returns.

### `NameLookup`

When sandbox code references a name not in the current scope (after a
snapshot resume, typically), Monty yields a `NameLookup` and the host can
supply the binding. This is the mechanism behind the official
`hackmonty.py` CLI's `--globals` argument.

## Attack surface

### 1. Type-coercion asymmetry

`monty-python/src/convert.rs` does `monty_to_py` / `py_to_monty`. Any
round-trip that is **not identity** is a potential gadget:
- `float('nan')` ↔ `f64::NAN` — NaN payload bits may diverge.
- Python `int` ↔ Rust `i64` / `BigInt` — overflow boundary.
- `bytes` ↔ `&[u8]` vs. `str` — encoding confusion (non-UTF-8 bytes).
- `datetime` with non-UTC tzinfo — tz name string preserved?
- Dataclass round-trip — does `dispatch_method_call` cache state per
  instance? (It uses `DcRegistry`, worth reading in full.)

### 2. Exception smuggling

`exceptions::exc_py_to_monty` converts a host `PyErr` into a Monty
exception. If the host raises an exception whose `args` contain a Python
object with a `__repr__` that formats host-private info (e.g. an `OSError`
with path `"/app/secret.txt"`), that string may land **inside the
sandbox's traceback** where user code can `str()` it.

### 3. NameLookup + external bridge over snapshot

`monty-python/src/async_dispatch.rs` handles the async version of the
pause/resume loop. A carefully crafted snapshot (hand-forged — see
`10_snapshot_resume.md`) combined with a NameLookup could bind a Rust host
object whose attribute access triggers effects outside what the sandbox
would normally reach.

### 4. `dispatch_method_call` reflection

The host calls `py_self.bind(py).getattr(function_name)` on a dataclass
instance passed back to the sandbox. The `function_name` is supplied by
the sandbox (through the VM). This is `getattr` with sandbox-controlled
input. If the dataclass instance has any attribute that returns host-private
data (e.g. a property that reads env or files), the sandbox can call it.

**This is the single most interesting primitive for the bounty.** The
hackmonty honeypot uses this bridge. If its globals expose any dataclass
with a property/method that eventually touches `SECRET` or
`/app/secret.txt`, the sandbox wins.

### 5. Method-call kwargs key type confusion

`PyDict::new(py)` with `set_item(py_key, py_value)` uses sandbox-supplied
keys. Python dicts accept any hashable key. If the key's `__hash__` or
`__eq__` on the host side is surprising, this can collide with special
dispatcher keys.

## Concrete probes

1. Enumerate every `OsFunction` variant from the sandbox and record the
   host's response type/shape for each.
2. Try to cause `exc_py_to_monty` to carry a traceback that includes
   `/app/*` paths.
3. Feed a dataclass back into the host with a method name that might hit a
   bound method on an *unrelated* host class (e.g. `__subclasshook__`,
   `__init_subclass__`, `__reduce__`).
4. Snapshot+resume with a mangled cell that re-binds a host name to a
   different host object on the second leg.
