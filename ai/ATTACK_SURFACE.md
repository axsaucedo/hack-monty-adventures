# Attack Surface

_Status: stub. Enumerated in Phase 5._

## Entry points
- `POST /run/` JSON body — `code` string, optional fields per Swagger/Redoc docs
- External function responses (globals file supplied to host, roundtripped into
  interpreter) — trust boundary for us-as-attacker is upstream; for the agent
  calling Monty locally, it is the interpreter→host boundary

## Trust boundaries
- User code (untrusted) ↔ Monty VM
- Monty VM ↔ host process (env vars, /app/secret.txt, network, FS)
- hackmonty.com FastAPI wrapper ↔ Monty
