# Threat Model (STRIDE-style)

_Status: stub. Populated in Phase 5 after Phase 2 deep-dives._

## Layers analyzed
1. Input layer (HTTP body, headers) → Pydantic validation
2. Transport to interpreter (code string, globals)
3. Parser → AST
4. Compiler → bytecode/IR
5. VM execution
6. Object/type system
7. Memory & refcount invariants
8. Exception & unwind machinery
9. Async runtime
10. Stdlib shims
11. External function bridge
12. Snapshot serialize/deserialize
13. Resource-limit enforcement
14. PyO3/FFI boundary
15. Process-level isolation (env vars, FS, network) — the *target* surface
16. Observability side-channel (Logfire)

Per layer: assets · trust boundary · documented mitigations · hypothesized bugs
· test ideas. Hypotheses flow into `HYPOTHESES.md`.
