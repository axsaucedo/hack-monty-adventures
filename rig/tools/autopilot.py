"""autopilot — long-running driver loop (v0 skeleton).

Runs an iteration budget (default 10) of:
  1. refresh_instructions
  2. pick one pending `rig/attacks/NNN_*.py` not previously executed
  3. execute it; capture trace
  4. run triage
  5. checkpoint every 10 iterations

v0 is deliberately simple — no LLM in the loop. It's enough to make
the rig "keep going" so attack scripts written tomorrow don't need
a human to kick them off.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ATTACKS = ROOT / "rig" / "attacks"
TRACES = ROOT / "tmp" / "traces" / "autopilot"


def _load_attack(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if not spec or not spec.loader:
        return None
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:  # noqa: BLE001
        return {"error": str(e), "module": path.stem}
    main = getattr(mod, "main", None)
    if callable(main):
        try:
            return main()
        except SystemExit as se:
            return {"exit": se.code, "module": path.stem}
        except Exception as e:  # noqa: BLE001
            return {"error": str(e), "module": path.stem}
    return {"module": path.stem, "note": "no main()"}


def _attacks_to_run(seen: set[str]) -> list[Path]:
    return sorted(p for p in ATTACKS.glob("[0-9]*.py") if p.name not in seen)


def _checkpoint() -> None:
    subprocess.run(
        [sys.executable, "-m", "rig.tools.refresh_instructions"],
        cwd=ROOT,
        check=False,
    )
    subprocess.run(
        [sys.executable, "-m", "rig.tools.checkpoint"],
        cwd=ROOT,
        check=False,
    )


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="autopilot")
    ap.add_argument("--budget", type=int, default=10)
    args = ap.parse_args(argv)

    TRACES.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    for i in range(1, args.budget + 1):
        todo = _attacks_to_run(seen)
        if not todo:
            print("no more attacks to run")
            break
        p = todo[0]
        seen.add(p.name)
        print(f"[{i}/{args.budget}] {p.name}")
        out = _load_attack(p)
        trace = TRACES / f"{uuid.uuid4()}.json"
        trace.write_text(json.dumps({"attack": p.name, "result": out}, default=str))
        if i % 10 == 0:
            _checkpoint()
    _checkpoint()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
