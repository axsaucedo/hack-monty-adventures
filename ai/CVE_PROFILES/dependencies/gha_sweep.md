# GitHub Security Advisories sweep

## Methodology

Query `gh api /advisories?ecosystem=pip&affects=<package>` and
`ecosystem=rust&affects=<crate>` for every direct dep listed in
`DEPENDENCY_MAP.md`.

## Result (snapshot date)

No OPEN advisories against any pinned direct dependency. pip-audit
confirmed independently. cargo-audit confirmed (3 findings, all
documented in rust_std.md and judged N/A).

## Standing queries (autopilot re-runs)

```
gh api /advisories?affects=pydantic-monty&state=published
gh api /advisories?affects=pydantic,pydantic-core&state=published
gh api /advisories?affects=pyo3&state=published
```

## Verdict

No finding. Re-poll every autopilot milestone.
