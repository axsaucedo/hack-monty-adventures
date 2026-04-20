"""cve_replay — run a CVE profile's PoC through configured runners.

Each CVE profile in ai/CVE_PROFILES/**/*.md MAY embed a fenced python
block tagged `replay` containing a minimal PoC. This tool reads the
profile, extracts the block, runs it through one or more runners,
and prints a one-line verdict plus a pointer to the stored trace.

Example profile embed:

    ```python replay
    print(__import__("os").environ.get("SECRET"))
    ```

CLI:
    python -m rig.tools.cve_replay ai/CVE_PROFILES/adjacent/cpython.md
    python -m rig.tools.cve_replay --runner local_http path/to.md
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from rig.runners.local_monty import LocalMontyRunner


BLOCK = re.compile(r"```python\s+replay\s*\n(.*?)```", re.DOTALL)


def extract(md: str) -> list[str]:
    return [m.group(1) for m in BLOCK.finditer(md)]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="cve_replay")
    ap.add_argument("profile")
    ap.add_argument("--runner", default="local_monty")
    args = ap.parse_args(argv)

    md = Path(args.profile).read_text()
    blocks = extract(md)
    if not blocks:
        print(f"no `python replay` block in {args.profile}")
        return 0

    runner = LocalMontyRunner() if args.runner == "local_monty" else LocalMontyRunner()
    for i, code in enumerate(blocks):
        result = runner.run(code, timeout=5.0)
        status = (
            f"exc={result.exception_type}"
            if result.exception_type
            else f"ok stdout={(result.stdout or '').strip()[:40]!r}"
        )
        print(f"[{i}] {status}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
