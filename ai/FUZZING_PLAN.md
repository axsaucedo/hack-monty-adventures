# Fuzzing Plan

_Status: stub. Completed during Phase 7._

## Targets
- Parser (arbitrary source → Monty)
- Snapshot deserializer (arbitrary bytes → Monty)
- External-bridge decoder (arbitrary host-response shapes)

## Harnesses
- `cargo fuzz` harnesses (Rust-side, against submodule build) under
  `rig/fuzz/rust_fuzz/`.
- Hypothesis-based property tests (Python, against `local_monty`).
- Atheris where Python entry points exist.
- Grammar-guided fuzzer producing random-but-valid Python ASTs → Monty.
- Differential fuzzing: CPython vs Monty. Divergence → hypothesis seeds.

## Oracles
- Panic, crash, OOM, infinite loop (all bounded, never deployed against
  remote).
- Host-info leak in exception messages.
- Divergent stdout/exception class vs CPython on well-formed inputs.

## Budget & scheduling
Autopilot loop reserves ~15% of iterations for fuzz-derived payloads; the rest
for curated campaigns and CVE replay.
