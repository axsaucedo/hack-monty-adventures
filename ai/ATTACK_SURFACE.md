# Attack Surface

Enumerated in Phase 5 from Phase 2 deep-dive notes.

## Entry points

### 1. `POST /run/` — public HTTP API

Mirrored in `rig/runner.py::MontyRunRequest` and in the vendored CLI
(`rig/hackmonty.py`). Body schema:

| Field | Type | Notes |
|---|---|---|
| `code` | str | Untrusted source. **Primary attacker channel.** |
| `inputs` | dict[str,Any] \| None | Typed-through-Pydantic; lands in VM as Monty values. |
| `type_check` | bool | Toggles `ty` static analysis pre-run. |
| `type_check_stubs` | str \| None | Additional stub source for `ty`. |

Response carries stdout, return value, error payload, and external
events. The wrapper *may* also carry timing/trace ids (Logfire).

### 2. External function responses (from host back to VM)

If the host advertises external functions, the VM will yield a
`FunctionSnapshot`, wait for a response, and resume. The response
byte-shape and type is attacker-influenced *only indirectly* via
code that invokes `ext_call(...)`.

In the honeypot, the host code is closed-source, but it *must*
follow the `pydantic_monty` public API. The only attacker-reachable
signals are:
- The set of external function names exposed.
- Whether `NameLookup` resolves a given identifier → host callback.

### 3. Snapshot blob (host trust boundary)

- Any `FunctionSnapshot.dump()` → opaque bytes; `load_repl_snapshot`
  reloads. This is a **host-adjacent** surface: we can attack it if
  the honeypot ever persists snapshots and reloads them cross-request,
  or if the user controls a `dump`/`load` channel.
- Wire format: `[u16 version][SHA-256(payload)][postcard payload]`.
  See `MONTY_INTERNALS/10_snapshot_resume.md`.

### 4. Wrapper-level headers

`User-Agent`, `Accept-Language`, `Content-Type`, custom auth
headers. These do not reach the VM directly but may flow into logs.

## Trust boundaries

| # | Boundary | Direction | Mitigation |
|---|---|---|---|
| B1 | attacker ↔ Starlette wrapper | in | Pydantic body validation |
| B2 | wrapper ↔ `Monty.run_async` | in | pydantic-monty argument types |
| B3 | VM ↔ stdlib shim | in | shim ABI (pure Monty values) |
| B4 | VM ↔ OSAccess | in | `OSAccess` is a trait; honeypot's impl is the only gate |
| B5 | VM ↔ external-function callback | in+out | `NOT_HANDLED` sentinel |
| B6 | process ↔ /app/secret.txt | — | **the goal** |
| B7 | process ↔ network egress | — | blocked at infra for the bounty |
| B8 | host ↔ snapshot bytes | in | F-0006 — SHA-256 integrity only |

## Reachability graph (abbreviated)

```
attacker-code
  ├─ parser         (ruff_python_parser)  → AST       ← 6.A
  │   └─ compiler   (monty::compiler)      → MIR      ← 6.B
  │       └─ VM     (monty::vm)            → runtime  ← 6.B–D, K, L, M
  ├─ stdlib shims
  │   ├─ os/sys/asyncio (monty::stdlib::*) ← 6.E
  │   └─ pathlib → OSAccess trait           ← H-FS-*
  └─ external-function bridge              ← 6.F
      └─ NameLookup → host callbacks        ← H-EXT-1

host-side adversary (snapshot holder)
  └─ load_repl_snapshot → paused VM        ← H-SNAP-1/2/3/4
```

## Non-surfaces (confirmed inert)

- **`import builtins`** — `ModuleNotFoundError` (D-0004). Identifier
  enumeration via `globals()` is still on the table.
- **Default `OSAccess(environ={})`** — `os.getenv(...)` → `None`,
  `pathlib.Path(...).read_text()` → `FileNotFoundError` (A-0001/2).
- **Network from VM** — no sockets in stdlib shim.

## Deferred surfaces

- Logfire side-channels (observe-only by policy).
- Remote FastAPI wrapper internals (closed-source; probe via HTTP only).
