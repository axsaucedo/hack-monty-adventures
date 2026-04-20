"""triage — rank recent RunResult JSON traces by anomaly score.

Higher score = more interesting. Scoring heuristic (v0):
- +3 if exception_type matches one of the "novel" set (panic-like).
- +2 if stdout contains a path segment that looks like host FS.
- +2 if stderr is non-empty.
- +1 per external_event with kind != os_call / ext_call / name_lookup.
- +1 if runner != local_monty but exception differs from local baseline
  (only applied by runner_equiv; not here).

CLI:
    python -m rig.tools.triage tmp/traces/
prints top 20 traces, one per line, `<score> <path>`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


NOVEL_EXC = {
    "PanicException",
    "InternalError",
    "OverflowError",
    "RecursionError",
    "SystemError",
}

HOSTY_HINTS = ("/home/", "/Users/", "/root/", "/app/", "\\Users\\")


def score(rec: dict) -> int:
    s = 0
    etype = (rec.get("exception_type") or "").strip()
    if etype in NOVEL_EXC:
        s += 3
    stdout = rec.get("stdout") or ""
    if any(h in stdout for h in HOSTY_HINTS):
        s += 2
    if rec.get("stderr"):
        s += 2
    for ev in rec.get("external_events") or []:
        if ev.get("kind") not in ("os_call", "ext_call", "name_lookup"):
            s += 1
    return s


def main(argv: list[str]) -> int:
    root = Path(argv[0]) if argv else Path("tmp/traces")
    scored: list[tuple[int, Path]] = []
    for p in root.rglob("*.json"):
        try:
            rec = json.loads(p.read_text())
        except Exception:
            continue
        scored.append((score(rec), p))
    scored.sort(reverse=True)
    for s, p in scored[:20]:
        print(f"{s:>3} {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
