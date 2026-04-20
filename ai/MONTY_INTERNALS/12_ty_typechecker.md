# 12 — `ty` typechecker integration

## Source map

- `crates/monty-type-checking/` — the integration crate.
- `crates/monty-typeshed/` — bundled stubs.
- `ty_*` external deps (git pinned to same `6ded4bed` as ruff).

## When is `ty` invoked?

- `Monty.type_check(code)` / `MontyRepl.type_check(code)` — one-shot check.
- `Monty(code, type_check=True)` / `feed_run(..., skip_type_check=False)` — runs before execution.
- The wrapper also exposes `type_check`/`type_check_stubs` fields on `POST /run/`.

## Attack surface

- `ty` parses its own schema of stubs; a malformed stub could panic
  or mis-type a call. Since stubs are attacker-supplied via
  `type_check_stubs`, this is a live surface.
- Any divergence between what `ty` proves safe and what the VM
  actually does is a potential gadget (classic "typechecker doesn't
  match runtime" bug).

## Hypotheses seeded

- **H-TY-1**: attacker stub claims `ext_call` has return type `str` when it actually returns an object with a hostile `__repr__` — does the VM trust the type?
- **H-TY-2**: `ty` panic on malformed stub ≠ Monty panic — any way to turn ty panic into a monty panic that exposes state?

## Deferred

`ty` is a large dependency (90+ crates in the tree). Full audit is out of
near-term scope unless a 6.I probe reports an anomaly.
