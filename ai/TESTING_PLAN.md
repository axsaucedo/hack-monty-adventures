# Testing Plan

_Status: stub. Completed during Phase 6._

## Layers
1. **Smoke** — `tests/test_rig_smoke.py`: each runner prints `2` for `print(1+1)`.
2. **Equivalence** — `tests/test_runners_equivalence.py`: corpus of payloads
   must match byte-for-byte between `local_monty` and `local_http`. Divergence
   fails CI.
3. **Regression** — `tests/test_corpus_regression.py`: known behaviors pinned
   so an upstream Monty update cannot silently change semantics we rely on.
4. **Attack cases** — `tests/attack_cases/`: parametrized execution of curated
   campaign payloads, checking for expected outcomes (inert / anomaly).

## Manual iteration loop
See `ai/RIG_ARCHITECTURE.md`. Intended to be sub-second per round locally.

## Remote validation
See `ai/REMOTE_VALIDATION_PROTOCOL.md`. Gated on local success or a strong
anomaly signal.
