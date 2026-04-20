"""005 — Snapshot wire-framing probes (H-SNAP-1 / P-SNAP-1a..c).

Unlike earlier attacks this one does NOT go through `LocalMontyRunner`.
Snapshot forgery is a host-side attack: the adversary holds a paused
snapshot blob and feeds it to `load_repl_snapshot`. We drive that API
directly via `rig.tools.snapshot_forger`.

Results are logged into ai/ATTACK_LOG.md by hand (no runner trace).
"""

from __future__ import annotations

from rig.tools.snapshot_forger import (
    SnapshotBlob,
    break_digest,
    bump_version,
    capture_ext_call_snapshot,
    mutate_payload,
    truncate,
)


def main() -> None:
    import pydantic_monty as pm

    blob = capture_ext_call_snapshot()
    parsed = SnapshotBlob.from_bytes(blob)
    print(f"[baseline] len={len(blob)} version={parsed.version} payload={len(parsed.payload)}")

    # P-SNAP-1a — digest flip (expected: rejected; integrity check is real)
    try:
        pm.load_repl_snapshot(break_digest(blob))
        print("P-SNAP-1a !!! loaded with flipped digest (F-0006 stronger)")
    except ValueError as e:
        print(f"P-SNAP-1a rejected: {e}")

    # P-SNAP-1b — version skew (expected: all rejected)
    for v in (0, 1, 3, 999, 0xFFFF):
        try:
            pm.load_repl_snapshot(bump_version(blob, v))
            print(f"P-SNAP-1b[v={v}] loaded")
        except ValueError as e:
            print(f"P-SNAP-1b[v={v}] rejected: {e}")

    # P-SNAP-1c — truncation
    for k in (0, 10, 50, 100, 200):
        try:
            pm.load_repl_snapshot(truncate(blob, k))
            print(f"P-SNAP-1c[keep={k}] loaded")
        except ValueError as e:
            print(f"P-SNAP-1c[keep={k}] rejected: {e}")

    # P-SNAP-1d — identity mutation with recomputed digest (attacker-control proof)
    out = mutate_payload(blob, lambda p: p)
    snap, _repl = pm.load_repl_snapshot(out)
    print(f"P-SNAP-1d identity+recompute loaded: fn={snap.function_name} args={snap.args}")


if __name__ == "__main__":
    main()
