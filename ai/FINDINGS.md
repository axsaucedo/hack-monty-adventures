# Findings

Confirmed-interesting behaviors that warrant deeper exploration. Not
necessarily exploits — anomalies, unexpected side effects, divergences from
CPython, leaked host info.

Format:
```
## F-NNNN · <family> · <severity: anomaly | info-leak | partial-escape | full-escape>
Discovered: <date> · <runner>
Summary: <one paragraph>
Minimal repro: rig/attacks/NNN_*.py
Reproduced on: local_monty | local_http | remote
Next steps: <list>
```
