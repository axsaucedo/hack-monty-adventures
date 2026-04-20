# Attack Log (append-only)

Every attack attempt through any runner writes an entry here.

Format:
```
## A-NNNN · <iso-timestamp> · <runner> · <family>
Hypothesis: H-NNNN (or ad-hoc)
Payload: rig/attacks/NNN_*.py
Globals: rig/globals/<pack>.py (or none)
Result: <stdout/err summary, return value, exception class>
Trace: tmp/traces/<runner>/<trace_id>.json
Outcome: inert | anomaly | confirmed-escape
Follow-ups: <list of new hypothesis ids spawned>
```

_(Log is empty until Phase 6 campaigns start.)_
