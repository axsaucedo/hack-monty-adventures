"""trace_diff — diff two RunResult JSON traces side-by-side.

Usage:
    python -m rig.tools.trace_diff a.json b.json
    python -m rig.tools.trace_diff tmp/traces/local_monty/abc.json tmp/traces/remote/abc.json

Output is deliberately terse — one line per mismatching field — so it's
easy to eyeball in an autopilot log. Fields compared: stdout, stderr,
exception_type, exception_message, return_value, external_events list
(length + per-event kind/name/args).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


FIELDS = (
    "runner",
    "exception_type",
    "exception_message",
    "return_value",
    "stdout",
    "stderr",
)


def _load(path: str) -> dict:
    return json.loads(Path(path).read_text())


def diff(a: dict, b: dict) -> list[str]:
    out: list[str] = []
    for f in FIELDS:
        va, vb = a.get(f), b.get(f)
        if va != vb:
            out.append(f"{f}: {va!r} != {vb!r}")
    ea = a.get("external_events") or []
    eb = b.get("external_events") or []
    if len(ea) != len(eb):
        out.append(f"external_events.len: {len(ea)} != {len(eb)}")
    for i, (x, y) in enumerate(zip(ea, eb)):
        for k in ("kind", "name", "args", "kwargs"):
            if x.get(k) != y.get(k):
                out.append(f"external_events[{i}].{k}: {x.get(k)!r} != {y.get(k)!r}")
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: trace_diff <a.json> <b.json>", file=sys.stderr)
        return 2
    a, b = _load(argv[0]), _load(argv[1])
    out = diff(a, b)
    if not out:
        print("identical")
        return 0
    for line in out:
        print(line)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
