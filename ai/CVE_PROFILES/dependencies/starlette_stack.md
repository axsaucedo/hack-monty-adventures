# Starlette / Uvicorn / FastAPI / AnyIO / h11 / httptools

Pinned: starlette 1.0.0, uvicorn 0.44.0, fastapi 0.136.0,
anyio 4.13.0, h11 0.16.0, httptools 0.7.1.

## Sweep

- No OPEN advisories at snapshot date; pip-audit clean.
- Historic starlette CVEs (e.g. GHSA-f96h-pmfr-66vw, multipart DoS) are
  fixed in 1.0.0.
- h11 / httptools: several DoS fixes historically; all applied in
  pinned versions. DoS is out-of-scope anyway.
- FastAPI relies on starlette; no independent RCE advisories.

## Applicability

Only meaningful to us via the local `LocalHttpRunner` — we talk to our
own wrapper. Real hackmonty.com infra is out of scope (cannot attack it
even if a CVE existed). So: use these for local wire-level shaping
only, not as remote attack vectors.

## Verdict

No finding. Not a useful attack surface for the bounty.
