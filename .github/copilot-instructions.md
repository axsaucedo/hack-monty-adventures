# Copilot Instructions — Hack Monty

> **READ THIS FIRST, EVERY ITERATION.** This is the canonical working memory
> for the long-running autopilot. It is rewritten at every milestone and every
> `AUTOPILOT_CHECKPOINT_EVERY` iterations (default 10). If something here
> conflicts with in-memory assumptions, **this file wins** — re-read it.

_Last refreshed: Phase 2 in-flight, iteration ~20._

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
3. **No DoS** as an attack. Bounded resource use; crash findings go to
   `FINDINGS.md` as observations, never hurled at remote.
4. **No social engineering**, **no Render-infra attacks**, **no DoS of
   Pydantic services**.
5. **Remote traffic is Logfire-public.** No real secrets / PII / unrelated
   tokens in request bodies or headers. The `User:` hash is fine.
6. **Commit trailer on every commit**:
   ```
   Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>
   ```
   Conventional Commits, one logical change per commit, byte-sized diffs.
7. **Never prompt the user during autopilot.** Diagnose, retry, document,
   continue. The one soft block: `HACKMONTY_USER_SECRET` missing → skip
   remote, keep going locally.

## 3. Current phase

**Phase 2 — Reconnaissance & subsystem deep dives (in progress).**

Sub-state: 3 of 15 deep dives first-pass complete (stdlib shims, external
bridge, path security). Rig MVP runnable — Runner ABC, LocalMonty (stub),
LocalHttp (Starlette wrapper), Remote (guarded by HACKMONTY_USER_SECRET),
run_attack CLI, 001 baseline smoke attack. Tests green.
Next: snapshot/resume + resource-limits + memory deep dives; wire
LocalMontyRunner to the actual `pydantic_monty` wheel; run cargo-audit /
pip-audit for Phase 4 seed.

## 4. Latest checkpoint

[`ai/progress/progress-003.md`](../ai/progress/progress-003.md) — Phase 2
first-pass + rig MVP.

## 5. Top live hypotheses

_(seed set derived from the 10 high-interest surfaces in `MONTY_ARCHITECTURE.md`;
will be reranked once `ai/HYPOTHESES.md` is populated with formal entries during
Phase 2.)_

1. `fs::path_security::resolve_path` may have a TOCTOU or symlink edge that
   escapes the mount root (the explicit invariant is the brightest target).
2. `modules/os.rs` surfaces — any env var path that falls back to the real
   process environment hits the `SECRET` bounty directly.
3. `modules/json/` + jiter parse of hand-crafted inputs may produce host-side
   state that leaks when serialized back through the external bridge.
4. `modules/re.rs` backreferences (fancy-regex) — capture group aliasing or
   engine state reuse across inputs.
5. Snapshot/postcard — malformed-but-accepted snapshot may restore state with
   invariants an attacker can exploit on resume.
6. Error reporting — Rust panics or tracebacks that leak `/app/...` paths or
   host binary info even without full escape (partial bounty material).
7. External function bridge — exception round-trip may preserve host types
   that can be introspected from Python.
8. `long_int` / num-bigint allocation-refusal window may leave a partially
   initialized object that triggers later UB (requires careful, non-DoS probe).
9. fstring parser edges (encoding, nesting, format spec).
10. PyO3 wheel (`monty-python`) — additional surface only the wheel exposes.

## 6. Recent findings

_(tail of `ai/FINDINGS.md` — empty; Phase 6 has not started.)_

## 7. Recent dead ends

_(tail of `ai/DEAD_ENDS.md` — empty.)_

## 8. Next actions queue

Pulled from SQL `todos` where `status='pending'` and all deps `status='done'`.
Top candidates right now:

1. `p2-memory` — `ai/MONTY_INTERNALS/05_memory_refcount.md` (heap aliasing).
2. `p2-external-bridge` — `09_external_bridge.md` (closest to bounty target).
3. `p2-stdlib-shims` — `08_stdlib_shims.md` (direct env/FS reach).
4. `p2-parser` — `01_parser.md` (coverage baseline).
5. `p2-vm` / `p2-objmodel` / `p2-async` / `p2-exceptions` — structural maps.
6. `p2-snapshot` — snapshot/postcard trust boundary deep dive.
7. `p2-pyo3-ffi` — catalogue every `unsafe` block.
8. `p3-cargo-tree` / `p3-pip-tree` — dep-map for Phase 4 CVE sweep.
9. Runner MVP: `rig/runner.py` + `rig/runners/local_monty.py` so manual
   iteration works against a local, Docker-wrapped Monty.
10. `p5-threat-model` — STRIDE per layer, using the internals docs.

## 9. Environment state

- OS: Darwin (user's local machine). Docker available.
- Monty submodule SHA: `4a942bb6ad9d4fe84a48a59fb87d671aea74e04f`.
- Rust toolchain: rustc 1.90+, Rust 2024 edition (workspace `Cargo.toml`).
- Rig Python: 3.12+ per `pyproject.toml`.
- Docker images (not yet built): `hack-monty/monty:dev`, `…/rig:dev`,
  `…/fuzz:dev`. Build with `just docker-build`.
- `HACKMONTY_USER_SECRET`: unknown on disk; `.env` is gitignored. Treat as
  absent → skip remote campaigns until user sets it.
- Official CLI vendored at `rig/hackmonty.py` (do not edit in place).

## 10. Refresh metadata

- Iteration counter: ~10 (bootstrap + Phase 1 complete).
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
