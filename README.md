# Hack Monty

Legal, in-scope research scaffolding for the
[Hack Monty $5,000 bounty](./INSTRUCTIONS.md) — escape the `pydantic-monty`
sandbox at `hackmonty.com` and read `/app/secret.txt` or the `SECRET` env var.

> **The master status file is
> [`.github/copilot-instructions.md`](./.github/copilot-instructions.md).**
> It is continuously refreshed with current phase, top hypotheses, recent
> findings/dead-ends, and the next-action queue. Always read it first.

## Layout
- `monty/` — `pydantic/monty` as a git submodule (pinned SHA).
- `rig/` — testing rig (runners, attacks, corpora, fuzzers, tools).
- `tests/` — smoke / equivalence / regression / attack cases.
- `docker/` + `docker-compose.yml` — containerized build/test/fuzz.
- `ai/` — all documentation:
  - `RULES_OF_ENGAGEMENT.md` (distilled bounty rules — read first)
  - `MONTY_ARCHITECTURE.md` + `MONTY_INTERNALS/`
  - `DEPENDENCY_MAP.md`, `CVE_RESEARCH.md`, `CVE_PROFILES/`
  - `THREAT_MODEL.md`, `ATTACK_SURFACE.md`, `ATTACK_TAXONOMY.md`
  - `HYPOTHESES.md`, `ATTACK_LOG.md`, `FINDINGS.md`, `DEAD_ENDS.md`
  - `RIG_ARCHITECTURE.md`, `TESTING_PLAN.md`, `FUZZING_PLAN.md`
  - `TRIAGE_PLAYBOOK.md`, `REMOTE_VALIDATION_PROTOCOL.md`, `DOCKER_PLAYBOOK.md`
  - `DISCLOSURE_TEMPLATE.md`, `AUTOPILOT_LOOP.md`
  - `progress/progress-NNN.md` (one per checkpoint) + `PROGRESS_INDEX.md`
- `tmp/` — gitignored scratch (traces, snapshots, fuzz corpora, SBOM).

## Quick start
```bash
cp .env.example .env     # fill HACKMONTY_USER_SECRET locally
git submodule update --init --recursive
just install
just docker-build
just test
```

## Rules (non-negotiable)
See [`ai/RULES_OF_ENGAGEMENT.md`](./ai/RULES_OF_ENGAGEMENT.md):
- No PRs that introduce vulns anywhere.
- No DoS, no social eng, no Render attacks.
- No library-source mods.
- Never put real secrets in request bodies (Logfire is public).
