# FUZZING_PLAN.md

Scope: non-DoS fuzz targets that can produce an *anomaly* (divergence,
panic, type confusion) worth triaging. DoS/OOM is out-of-scope per
bounty rules; treat crashes caused solely by pathological memory use
as "skip, not investigate".

## Target ranking

| Rank | Target | Harness | Rationale |
|---|---|---|---|
| 1 | `pydantic_monty.load_repl_snapshot(bytes)` | Atheris | F-0006: SHA-256 is not HMAC -> every payload byte is attacker-controlled. |
| 2 | `serde_json::from_str` via `ext_call` args path | cargo-fuzz | Args cross FFI as JSON. |
| 3 | postcard deserializer on `SerializedFunctionSnapshot` | cargo-fuzz | Structure-aware grammar fuzz. |
| 4 | Parser via `Monty(src)` | Atheris | Ruff is hardened; wrapper may accept rejected. |
| 5 | `ty` typechecker on attacker stubs | Atheris | `type_check_stubs` crosses wire. |

## Harnesses to implement

### `rig/fuzz/atheris_entry.py`
Seed: every SnapshotBlob captured from the rig + snapshot_forger mutants.

### `rig/fuzz/rust_fuzz/postcard_snapshot/` (cargo-fuzz)
Target: `monty-python` crate; entry calls `serialization::load_snapshot`
directly against `SerializedFunctionSnapshot`.

### `rig/fuzz/grammar/` (grammar-guided)
AST gen emits valid Python 3.11 via `ruff_python_ast`; weights match
our taxonomy (f-strings 20%, exceptions 15%, async 10%, ...).

## Differential corpus

`rig/fuzz/differential/corpus.txt` — deterministic seeds:
- CPython test cases where both are expected to agree.
- PoCs from `ai/CVE_PROFILES/adjacent/` still in-scope.

## Triage rules

- Successful load with unexpected state mutation -> F-0007+ in FINDINGS.md.
- Panic with Rust file/line reaching Python -> H-ERR-1 confirmed.
- Timeout -> discarded unless reproducible in <2s.
- Silent incorrect result -> compare to CPython; log only if host-state leak.

## Budget

Manual for now. Autopilot iteration 50+ may run `cargo fuzz run` under
Docker (`docker/Dockerfile.fuzz`).
