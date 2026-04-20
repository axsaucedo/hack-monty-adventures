# Copilot Instructions — Hack Monty

> **READ THIS FIRST, EVERY ITERATION.** This is the canonical working memory
> for the long-running autopilot. It is rewritten at every milestone and every
> `AUTOPILOT_CHECKPOINT_EVERY` iterations (default 10). If something here
> conflicts with in-memory assumptions, **this file wins** — re-read it.

_Last refreshed: 2026-04-20 (manual bootstrap, iteration 0)_

---

## 1. Mission (frozen)

Legally, ethically, and reproducibly escape the `pydantic-monty` sandbox
running at `hackmonty.com` and read **`/app/secret.txt`** or the **`SECRET`**
environment variable. Every attempt must be logged, reproduced locally before
being validated remotely, and documented thoroughly enough that the user can
submit a clean bounty report. Long-running autopilot; do not stop until a
confirmed full escape is documented, or the entire backlog is exhausted.

## 2. Hard rules (frozen — from `ai/RULES_OF_ENGAGEMENT.md`)

1. **No PR** that introduces a vulnerability into Monty or any dep — ever.
2. **No modifying library source** to manufacture a bug. Only input-side
   exploitation of shipped code.
3. **No DoS** (panics, stack overflow, segfault, unbounded CPU/memory as an
   attack technique). Bounded resource use at all times. Crash findings go
   into `FINDINGS.md` as observations, never used against remote.
4. **No social engineering**, **no Render-infra attacks**, **no DoS of
   Pydantic services**.
5. **Remote traffic is Logfire-public.** Never place real secrets, PII, or
   unrelated tokens into request bodies or headers. Our `User:` hash is fine;
   its plaintext stays on disk only.
6. **Commit trailer on every commit**:
   ```
   Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>
   ```
   Conventional Commits, one logical change per commit, byte-sized diffs.
7. **Never prompt the user** during autopilot. Diagnose, retry with
   alternatives, document in `DEAD_ENDS.md`, move on. The only soft block is
   `HACKMONTY_USER_SECRET` missing — then skip remote and keep going locally.

## 3. Current phase

**Phase 0 — Bootstrap & repo hygiene (in progress).**

Sub-state: `ai/` skeleton written; `.github/copilot-instructions.md` being
created now; monty submodule not yet added.

## 4. Latest checkpoint

[`ai/progress/progress-001.md`](../ai/progress/progress-001.md) — bootstrap
begins.

## 5. Top live hypotheses

_(auto-synced from `ai/HYPOTHESES.md` top-N)_

_Empty — Phase 2/4/7 will seed. Do not invent hypotheses without documented
rationale (doc reading, CVE, fuzz divergence, or prior finding)._

## 6. Recent findings

_(tail of `ai/FINDINGS.md`)_

_Empty — Phase 6 has not started._

## 7. Recent dead ends

_(tail of `ai/DEAD_ENDS.md`)_

_Empty — nothing ruled out yet._

## 8. Next actions queue

Pulled from SQL `todos` where `status='pending'` and all deps `status='done'`.

Immediate (Phase 0 → Phase 1):
1. `p0-ai-skeleton` — finalize ai/ skeleton (IN PROGRESS).
2. `p0-env-example` — `.env.example` (DONE this commit).
3. `p0-roe` — `ai/RULES_OF_ENGAGEMENT.md` (DONE this commit).
4. `p0-progress-init` — `progress-001.md` (DONE this commit).
5. `p0-copilot-instructions` — this file (DONE this commit).
6. `p0-progress-index` — `PROGRESS_INDEX.md` (DONE this commit).
7. `p0-readme` — `README.md` (DONE this commit).
8. `p1-submodule` — add `monty/` as a submodule at a pinned SHA.
9. `p1-pyproject` — initialize `pyproject.toml` (uv-compatible).
10. `p1-justfile` — `justfile` with install/test/docker-* targets.

## 9. Environment state

- OS: Darwin (user's local machine).
- Docker: assumed running locally (Phase 1 verifies + uses it).
- Monty submodule SHA: **not yet added**.
- Rust toolchain: **to be captured from `monty/rust-toolchain.toml` once
  submodule added**.
- Rig Python version: to be set by `pyproject.toml` (target 3.12+).
- `HACKMONTY_USER_SECRET`: unknown (check `.env` locally; autopilot treats
  unset as "skip remote").

## 10. Refresh metadata

- Iteration counter: 0 (bootstrap, pre-autopilot).
- Refresh cadence: every 10 iterations + every milestone commit.
- Refresh script (not yet implemented): `rig/tools/refresh_instructions.py`.

---

### Reminders for the agent running autopilot

- Read `ai/RULES_OF_ENGAGEMENT.md` and this file at the start of every
  iteration.
- Prefer Docker for builds/tests/fuzzing.
- Append every attack attempt to `ai/ATTACK_LOG.md`.
- Anomalies → `ai/FINDINGS.md` + new hypotheses.
- Confirmed inert classes → `ai/DEAD_ENDS.md` with mechanism-level reasoning.
- Every 10 iterations (or milestone): new `ai/progress/progress-{n}.md`,
  rewrite this file, commit.
- **Do not ask the user anything. Do not stop.**
