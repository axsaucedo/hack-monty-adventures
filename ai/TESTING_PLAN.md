# Testing Plan

Phase-6 test layout. Every test runs in the same venv the rig uses.

## Layers

### 1. Smoke (`tests/test_rig_smoke.py`)

Six tests:

- `print(1+1)` through `LocalMontyRunner` emits `"2"`.
- `1+1` returns `2`.
- `raise RuntimeError("x")` is captured as `exception_type=RuntimeError`.
- Syntax error is captured as `syntax_error=...`.
- Timeout wraps as `exception_type="RIG/Timeout"`.
- Degraded fallback when `pydantic_monty` is absent (`RIG/NotInstalled`).

### 2. Equivalence (`tests/test_runners_equivalence.py`) — pending

Corpus of small payloads; for each, assert
`LocalMontyRunner.run(code) == LocalHttpRunner.run(code)` modulo
trace metadata. Any divergence is a runner bug or a wrapper bug.
Until the local HTTP wrapper exists, this layer is skipped.

### 3. Regression (`tests/test_corpus_regression.py`) — pending

Pinned behaviors we rely on so a `monty` submodule bump cannot
silently change semantics. Seed cases:

- `os.getenv("X")` → `None` under default OSAccess.
- `import builtins` → `ModuleNotFoundError`.
- Snapshot round trip: capture → `load_repl_snapshot` → `resume` → complete.

### 4. Attack cases (`tests/attack_cases/`)

Parametrized runs of `rig/attacks/NNN_*.py` fixtures. Each asserts
*expected-outcome class* (inert / anomaly / success). Used so we
notice when a previously-inert probe starts producing anomalies.

## Manual iteration loop

```bash
# sub-second loop
python -m rig.tools.run_attack --id 005 --runner local_monty

# diff two runner outputs
python -m rig.tools.trace_diff --a local_monty --b local_http --code 'print(1)'

# pytest loop
pytest -q tests/
```

## Remote validation

Only after a strong local signal and only if `HACKMONTY_USER_SECRET`
is exported. See `REMOTE_VALIDATION_PROTOCOL.md`. The rig never
touches the network automatically.

## Fuzzing (P7)

- `cargo-fuzz` on `monty-fuzz` harnesses (existing upstream).
- Atheris harness wrapping `pm.load_repl_snapshot(bytes)` — fuzz
  the postcard schema under attacker control.
- Differential fuzzing CPython vs Monty — semantic-edge delta.

See `FUZZING_PLAN.md`.

## CI — currently local only

The bounty forbids pushing to the honeypot. Running any CI against
third-party infrastructure is out-of-scope. Local commits only.
