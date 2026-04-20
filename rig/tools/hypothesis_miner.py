"""hypothesis_miner — append new hypotheses to ai/HYPOTHESES.md.

Inputs:
- ai/FINDINGS.md tail — each new F-NNNN that doesn't yet have a paired
  H-NNNN hypothesis.
- tmp/traces/**.json — anomaly-scored traces from triage.py.

Output: appends `- [ ] H-XXXX-N: <text>` lines under a dated heading.

This is a stub with deterministic, testable structure; the autopilot
can sharpen it by calling an LLM to phrase real hypotheses.
"""

from __future__ import annotations

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FINDINGS = ROOT / "ai" / "FINDINGS.md"
HYPOTHESES = ROOT / "ai" / "HYPOTHESES.md"

F_RE = re.compile(r"^F-(\d{4})\b", re.MULTILINE)


def existing_pairs() -> set[str]:
    if not HYPOTHESES.exists():
        return set()
    return set(re.findall(r"from F-(\d{4})", HYPOTHESES.read_text()))


def main(_argv: list[str]) -> int:
    if not FINDINGS.exists():
        print("no findings file")
        return 0
    findings_txt = FINDINGS.read_text()
    all_f = set(F_RE.findall(findings_txt))
    paired = existing_pairs()
    unpaired = sorted(all_f - paired)
    if not unpaired:
        print("no new findings to mine")
        return 0

    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with HYPOTHESES.open("a") as f:
        f.write(f"\n## Mined {date}\n\n")
        for fid in unpaired:
            f.write(f"- [ ] H-from F-{fid}: follow-up probe for finding F-{fid}\n")
    print(f"mined {len(unpaired)} hypotheses")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
