"""Atheris harness for pydantic_monty.load_repl_snapshot.

Usage (manual):
    python -m rig.fuzz.atheris_entry <corpus_dir>

Target rationale: F-0006 confirmed SHA-256 is not HMAC -> every payload
byte is attacker-controlled. The verifier rejects digest mismatches but
the digest is recomputable. This is the highest-yield fuzz target.

Seed the corpus with:
- every SnapshotBlob captured by the rig (tmp/snapshots/)
- every output of snapshot_forger.mutate_payload
"""

from __future__ import annotations

import sys


def main() -> int:
    try:
        import atheris
    except ImportError:
        print("atheris not installed; run: pip install atheris", file=sys.stderr)
        return 2
    try:
        import pydantic_monty as pm
    except ImportError:
        print("pydantic_monty not installed", file=sys.stderr)
        return 2

    def TestOneInput(data: bytes) -> None:
        try:
            pm.load_repl_snapshot(data)
        except Exception:
            return

    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()
    return 0


if __name__ == "__main__":
    sys.exit(main())
