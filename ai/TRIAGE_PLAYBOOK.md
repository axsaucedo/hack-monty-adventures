# Triage Playbook

_Status: stub. Finalized in Phase 9._

## Anomaly score inputs
- Stdout / exception-class divergence vs CPython
- Unusual traceback depth or novel error text
- Non-zero duration outlier (without crossing DoS territory)
- Appearance of host-looking strings (paths with `/app/`, Rust panics,
  file descriptors)
- New opcode path hit (once we track coverage)

## Workflow
1. Runner produces `RunResult`.
2. `rig/tools/triage.py` scores and bucketizes.
3. High scores → new `FINDINGS.md` entry + follow-up hypotheses
   via `hypothesis_miner.py`.
4. Low scores → append one-liner to `ATTACK_LOG.md` only.
5. Confirmed inert classes → `DEAD_ENDS.md` with mechanism-level reasoning.
