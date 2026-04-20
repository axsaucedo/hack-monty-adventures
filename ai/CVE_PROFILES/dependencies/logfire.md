# Logfire SDK + OpenTelemetry exporter

Logfire is the observability backend used by hackmonty.com (per
INSTRUCTIONS.md: "request bodies are publicly visible in Logfire").

## Advisory status

- No OPEN advisories at snapshot date against `logfire` or its
  pydantic-maintained OTel exporter.
- OpenTelemetry python SDK: several historical trace-context parsing
  issues — all DoS/parser, none RCE — fixed in current minor.

## Applicability

Logfire is a **side-channel for us**, not an attack target:
- INSTRUCTIONS explicitly warn not to put real secrets in request
  bodies because Logfire is public.
- Conversely, server-side behavior may *diverge* based on inputs and
  that divergence might be observable via trace metadata (campaign 6.P).
- We MUST NOT attempt to exfiltrate via logfire endpoints — those are
  pydantic infrastructure, out of scope.

## Verdict

No finding. Relevant only for reminding the autopilot to keep secrets
out of bodies.
