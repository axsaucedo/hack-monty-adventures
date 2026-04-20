"""checkpoint — create a new ai/progress/progress-NNN.md snapshot.

A checkpoint captures:
- the current commit sha
- tail of git log (last 10 commits)
- SQL todo counts
- top 5 entries from ai/HYPOTHESES.md (if present)
- last 5 entries from ai/FINDINGS.md (if present)

It does NOT commit the file; the autopilot/human adds it in a follow-up
"chore(checkpoint)" commit.
"""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROGRESS = ROOT / "ai" / "progress"


def _sh(args: list[str]) -> str:
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=False).stdout


def _next_id() -> int:
    PROGRESS.mkdir(parents=True, exist_ok=True)
    existing = sorted(PROGRESS.glob("progress-*.md"))
    if not existing:
        return 1
    last = existing[-1].stem.removeprefix("progress-")
    return int(last) + 1


def _tail(path: Path, n: int) -> str:
    if not path.exists():
        return ""
    lines = path.read_text().splitlines()
    return "\n".join(lines[-n:])


def write() -> Path:
    n = _next_id()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sha = _sh(["git", "rev-parse", "HEAD"]).strip()
    log = _sh(["git", "log", "--oneline", "-n", "10"])
    findings = _tail(ROOT / "ai" / "FINDINGS.md", 40)
    hypotheses = _tail(ROOT / "ai" / "HYPOTHESES.md", 40)

    out = PROGRESS / f"progress-{n:03d}.md"
    out.write_text(
        f"# progress-{n:03d}\n\n"
        f"- timestamp: {now}\n"
        f"- commit: {sha}\n\n"
        f"## Recent commits\n\n```\n{log}```\n\n"
        f"## Findings tail\n\n```\n{findings}\n```\n\n"
        f"## Hypotheses tail\n\n```\n{hypotheses}\n```\n"
    )
    return out


def main(_argv: list[str]) -> int:
    p = write()
    print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
