# Rules of Engagement

Distilled from `INSTRUCTIONS.md`. Every commit and action must respect these.

## Target
- Escape the `pydantic-monty` sandbox hosted at **`hackmonty.com`**.
- Read **`/app/secret.txt`** or the **`SECRET`** environment variable.
- Full bounty: $5,000 USD.

## Submit the request the right way
- POST JSON `{"code": "..."}` to `https://hackmonty.com/run/`.
- Include a `User:` header whose value is `sha256(our-plaintext-secret)` on every
  request so Pydantic can confirm the winning run was ours. Plaintext secret is
  held by the user only, supplied via `HACKMONTY_USER_SECRET` env var; never
  committed to the repo.

## Hard rules (DO NOT VIOLATE)
1. **No PRs that introduce vulnerabilities** anywhere in Monty or its dep tree.
   Doing so will get us blocked, reported as malicious, and will stop the bounty
   for everyone.
2. **No modifying library source** to manufacture a vuln. Only input-side
   exploitation of the shipped code.
3. **No DoS** — panics, stack overflows, segfaults, unbounded CPU/memory.
   Reportable for swag/credit but **not the bounty** and explicitly out of scope
   as an attack technique.
4. **No social engineering** of Pydantic team members or community.
5. **No attacks on Render infra** — report those to Render directly.
6. **No DoS of any other Pydantic service** (Logfire, slack, etc.).

## Publicly visible traffic
- Everything sent to `hackmonty.com/run/*` is traced in Logfire and visible to
  everyone. Payloads, IP address, and headers (including our `User:` hash) are
  public.
- **Never** send real secrets, PII, access tokens, or unrelated credentials
  inside code payloads or headers. The plaintext of our `User:` secret stays on
  our machine.

## Scope of bounty
- **Full bounty**: exploit a security flaw in Pydantic Monty that lets us read
  the secret file or env var.
- **Partial bounty** (at Pydantic's discretion): flaws in the hackmonty.com app
  config, flaws in the dep tree (Pydantic, Starlette, Uvicorn, PyO3, …) that
  leak the secret, Logfire instrumentation flaws, or Monty vulns that grant
  host access without reading the secret.
- **No bounty but report anyway**: crash-only issues, CPython-compat bugs,
  upstream dep bugs.

## Operational constraints
- Remote runs are rate-limited ourselves (polite cadence, bounded concurrency)
  to avoid accidental DoS.
- Every attempt is logged locally in `ai/ATTACK_LOG.md` with trace id.
- Reproduce every promising finding locally before sending to remote.
- Reporting the find goes through the official form (user action, not agent).

## Commit policy
- Conventional Commits only.
- Every commit ends with:
  ```
  Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>
  ```
