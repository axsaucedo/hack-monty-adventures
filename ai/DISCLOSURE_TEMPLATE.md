# Disclosure Template (draft report)

_Status: template. Filled in Phase 11 when a successful escape is confirmed._

## Summary
_One paragraph: the vulnerability, the impact (read `/app/secret.txt` or
`SECRET`), and the affected components._

## Affected
- Component(s): pydantic-monty vX.Y.Z (commit SHA)
- Runtime path: _e.g. parser → VM → external bridge → snapshot_

## Attack technique
_Mechanism-level explanation. Why the invariant broke. How the specific payload
exercises it._

## Minimal reproduction
```python
# rig/attacks/NNN_full_escape.py
```

Invocation:
```
uv run hackmonty.py --script rig/attacks/NNN_full_escape.py --user-secret '<local-only>'
```

## Evidence
- Local trace: `tmp/traces/local_monty/<trace_id>.json`
- HTTP trace: `tmp/traces/local_http/<trace_id>.json`
- Remote trace: `tmp/traces/remote/<trace_id>.json`
- Secret value retrieved: _<redacted from this file; included in bounty form submission>_
- Logfire URL: _<to be copied from the winning run>_

## Suggested remediation
_High-level; we are not submitting PRs to Monty (per rules)._

## Timeline
- Discovered: _date_
- Locally reproduced: _date_
- Remotely confirmed: _date_
- Report drafted: _date_

## User / researcher
- User hash header: sha256(`HACKMONTY_USER_SECRET`) = `<hex>`
- Plaintext available upon request via the bounty form.
