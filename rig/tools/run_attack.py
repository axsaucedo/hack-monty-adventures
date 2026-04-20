"""`just attack N=NNN RUNNER=<name>` entrypoint.

Loads `rig/attacks/NNN_*.py` (expected to expose `CODE: str` and optional
`GLOBALS: ModuleType`), runs it through the selected runner, pretty-prints
the result, and appends a line to ai/ATTACK_LOG.md.

Manual iteration first — autopilot wraps this later.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

from ..runner import Runner

RUNNERS: dict[str, type[Runner]] = {}


def _lazy_runners() -> dict[str, type[Runner]]:
    """Import runners lazily so a broken dep in one runner doesn't break the CLI."""
    if RUNNERS:
        return RUNNERS
    try:
        from ..runners.local_monty import LocalMontyRunner

        RUNNERS["local_monty"] = LocalMontyRunner
    except Exception as exc:  # pragma: no cover
        print(f"[warn] local_monty unavailable: {exc}", file=sys.stderr)
    try:
        from ..runners.local_http import LocalHttpRunner

        RUNNERS["local_http"] = LocalHttpRunner
    except Exception as exc:  # pragma: no cover
        print(f"[warn] local_http unavailable: {exc}", file=sys.stderr)
    try:
        from ..runners.remote import RemoteRunner

        RUNNERS["remote"] = RemoteRunner
    except Exception as exc:
        print(f"[info] remote unavailable: {exc}", file=sys.stderr)
    return RUNNERS


def _find_attack(attack_id: str) -> Path:
    attacks_dir = Path(__file__).resolve().parent.parent / "attacks"
    matches = sorted(attacks_dir.glob(f"{attack_id}_*.py"))
    if not matches:
        raise SystemExit(f"No attack matching id={attack_id!r} in {attacks_dir}")
    if len(matches) > 1:
        raise SystemExit(f"Ambiguous attack id: {[m.name for m in matches]}")
    return matches[0]


def _load_attack(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"rig._attack_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "CODE"):
        raise SystemExit(f"{path}: attack must expose module-level CODE: str")
    return mod


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run a numbered attack script.")
    p.add_argument("--id", required=True, help="Attack id, e.g. 001")
    p.add_argument("--runner", default="local_monty", help="Runner name.")
    p.add_argument("--timeout", type=float, default=30.0)
    args = p.parse_args(argv)

    path = _find_attack(args.id)
    attack = _load_attack(path)
    runners = _lazy_runners()
    if args.runner not in runners:
        raise SystemExit(
            f"Unknown runner {args.runner!r}. Available: {sorted(runners)}"
        )
    runner = runners[args.runner]()
    result = runner.run(
        code=attack.CODE,
        globals=getattr(attack, "GLOBALS", None),
        timeout=args.timeout,
    )

    try:
        from rich.console import Console
        from rich.pretty import Pretty

        Console().print(Pretty(result))
    except ImportError:  # pragma: no cover
        print(result)

    return 0 if result.succeeded else 1


if __name__ == "__main__":
    raise SystemExit(main())
