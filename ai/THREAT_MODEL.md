# Threat Model — STRIDE per layer

Produced in Phase 5, informed by Phase 2 deep-dives. The asset under
attack is `/app/secret.txt` (or the `SECRET` env var) on the host
running the pydantic-monty wheel. The adversary is a caller of
`POST /run/` with arbitrary `code`. The bounty forbids DoS, so
**Availability** columns are omitted except where a DoS is an
observable proxy for a real attack (e.g. a panic reveals internal
state).

## 1. Input (HTTP request → Pydantic validator)

- Assets: request body, headers, Starlette context.
- Trust boundary: attacker ↔ wrapper.
- Mitigations (documented): Pydantic validation, Starlette body
  size caps (wrapper-specific), no auth so no AuthZ to bypass.
- Hypotheses: header smuggling (H-HDR-1), oversized body edges.

## 2. Transport to interpreter (code string + globals)

- Assets: the `code` field, optional `inputs` dict.
- Boundary: wrapper ↔ `Monty.run_async`.
- Mitigations: string is treated as source, not evaluated before
  parsing; inputs typed by Pydantic model.
- Hypotheses: encoding roundtrip loss (NFKC), UTF-8 vs WTF-8,
  inputs dict → VM object leakage.

## 3. Parser → AST (`ruff_python_parser`)

- Assets: parser state; source spans.
- Boundary: Monty ↔ Ruff parser.
- Known postures: Ruff is hardened and widely tested.
- Hypotheses: parser panic on malformed source (Spoofing of error
  type leaks host path). See 6.A campaign.

## 4. Compiler → bytecode/IR (Monty MIR)

- Assets: MIR IR; constant pool.
- Boundary: Monty compiler ↔ VM.
- Hypotheses: peephole/constant-folding edges (6.B).

## 5. VM execution (`monty::vm`)

- Assets: execution frame, operand stack, heap.
- Boundary: user-code ↔ runtime-injected intrinsics.
- Hypotheses: 6.B/6.C/6.D/6.L — frame introspection, dunder
  surprises, exception unwind, cross-frame state.

## 6. Object/type system (`monty::object`)

- Assets: `MontyObject` discriminant, `HeapId`, type descriptors.
- Boundary: VM ↔ heap.
- STRIDE — **Tampering** dominates here: invariant violations.
- Hypotheses: **H-SNAP-3, H-SNAP-4** (Repr/Cycle deserializable
  despite "output-only" invariant, HeapId unchecked).

## 7. Memory & refcount invariants (`monty::heap`)

- Assets: arena allocations, cycle tracker.
- Boundary: VM ↔ host allocator.
- Hypotheses: double-free via forged HeapId aliasing (H-SNAP-3
  downstream), drop-order during snapshot resume.

## 8. Exception & unwind machinery

- Assets: `__context__`, `__cause__`, tracebacks.
- Hypotheses: finalizer ordering reveals real paths, exception
  chain carries references past boundary (6.L).

## 9. Async runtime (pyo3-async-runtimes + tokio)

- Assets: task scheduling, cancellation, spawn_blocking.
- Hypotheses: 6.K — task leaks, cancellation races.

## 10. Stdlib shims (`monty::stdlib`)

- Assets: every re-exported name (`os`, `sys`, `re`, `json`,
  `datetime`, `asyncio`, `typing`).
- STRIDE — **Elevation of Privilege** via shim escape (6.E).
- Hypotheses:
  - `os.environ` reachable without OSAccess — **H-OS-1** (refuted A-0001).
  - `pathlib.Path(...).read_text()` bypass — **H-FS-1** (refuted A-0002).
  - `importlib` reaches host modules — blocked, `import builtins` fails (D-0004).

## 11. External function bridge

- Assets: `ext_call` dispatch, `NameLookup`, `NOT_HANDLED`.
- Boundary: sandbox ↔ host callback.
- Hypotheses: **H-EXT-1** — enumerate globals via NameLookup;
  external-function response type-confusion.

## 12. Snapshot serialize/deserialize (CURRENT TOP LEAD)

- Assets: snapshot blob, paused VM state.
- Boundary: host process ↔ serialized bytes (disk/network).
- STRIDE — **Tampering** + **Elevation**: forged blob = forged VM.
- Findings: F-0004 (HeapId no bounds check), F-0005 (Repr/Cycle
  deserializable), F-0006 (SHA-256 not HMAC).
- Hypotheses: H-SNAP-1/2/3/4. A-0005 confirmed the integrity gap
  empirically.

## 13. Resource-limit enforcement

- Assets: allocation budget, CPU budget.
- Hypotheses: boundary-crossing half-initialized state; **not DoS**.

## 14. PyO3/FFI boundary

- Assets: every `unsafe` block in `monty-python/src/`.
- Hypotheses: pyclass native-subclass pattern (CVE-adjacent to
  RUSTSEC-2026-0013 even though `abi3` is off in current build).

## 15. Process-level isolation (the TARGET surface)

- Assets: `/app/secret.txt`, `SECRET` env var, network egress.
- Mitigations: OSAccess abstraction strips most real FS/env by
  default; the honeypot explicitly threads a read-only mount.
- The bounty is a test of **every path** that reaches this layer.

## 16. Observability side-channel (Logfire)

- Assets: traces emitted during evaluation.
- **Observe-only** — bounty rules forbid exfiltration via traces.

## Summary matrix — open tampering leads (ranked)

1. **H-SNAP-1/3/4** — snapshot postcard payload forgery. Live.
2. **H-EXT-1** — external-bridge globals enumeration. Needs rewrite (D-0004).
3. **H-FS-1** — fs/common.rs overlay merge. Audit pending (p2-common-audit).
4. **H-HDR-1** — wrapper-side header handling. Low priority.

See `HYPOTHESES.md` for the full backlog.
