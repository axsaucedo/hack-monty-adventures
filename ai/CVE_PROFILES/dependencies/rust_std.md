# Rust stdlib advisories relevant to Monty

## Sweep methodology

`cargo audit` walks RustSec DB. Latest run: `tmp/cargo_audit.json`.

Relevant findings already profiled:

- RUSTSEC-2026-0013 (pyo3 0.28.0 type confusion, `abi3` only) — dormant; Monty doesn't set `abi3`.
- RUSTSEC-2026-0009 (time RFC2822 DoS) — DoS out-of-scope.
- RUSTSEC-2026-0097 (rand unsoundness with custom loggers) — not applicable.

Rust stdlib itself: no open advisories at snapshot date. Toolchain
pinned to monty's rust-toolchain.toml value (stable as of submodule
SHA).

## Hypothesis space

- Use-after-free or dangling-pointer patterns from historical Rust
  soundness bugs *cannot* be triggered via Monty's attacker surface
  (attacker reaches Rust only through PyO3, which mediates lifetimes).
- Still worth tracking for completeness; record any relevant advisory here.

## Verdict

No finding. Revisit every autopilot milestone.
