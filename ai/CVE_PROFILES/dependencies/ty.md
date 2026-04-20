# ty (astral typechecker) advisories

Pinned via monty's Cargo.toml to the ruff/ty git rev `6ded4bed`.

## Sweep

- Upstream `astral-sh/ty` is pre-1.0; advisories tracked on the
  repository's security tab (none public at snapshot date).
- Shares a code tree with `ruff`; ruff has had several fuzzer-found
  parser panics in the past year, all fixed on main. Any still-present
  panic in the pinned revision would surface as an H-TY-2 candidate
  (ty panic -> bubble to monty?).

## Applicability

High interest because attacker-controlled `type_check_stubs` are passed
straight to ty. See MONTY_INTERNALS/12_ty_typechecker.md for hypotheses
H-TY-1 / H-TY-2.

## Verdict

Worth targeted fuzzing (FUZZING_PLAN rank 5). No known CVE to replay
right now.
