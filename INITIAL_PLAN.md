# Hack Monty — Comprehensive, Multi-Phase Research & Exploitation Plan

> **Goal**: legally and ethically find a working escape of the `pydantic-monty`
> sandbox that reads `/app/secret.txt` or the `SECRET` env var on
> `hackmonty.com`, fully reproducible locally, with exhaustive documentation
> and a fast-iteration test rig. Run in long-running autopilot; iterate across
> a very large taxonomy of attack families and CVE-derived ideas until a
> successful attack is finalized or the search space is exhaustively covered.

## Guiding principles (non-negotiable)

- **Stay in scope** per `INSTRUCTIONS.md`:
  - No PR that introduces a vulnerability anywhere in the dep tree.
  - No DoS, no social engineering, no attacks on Render infra.
  - No modifying library source to "find" a vuln — only legitimate input-side exploitation.
  - Remote traffic is publicly visible in Logfire: **never** put real secrets into request bodies.
- **Reproducibility**: every finding has a local repro before touching remote.
- **Documentation-first**: every attempt, hypothesis, and result is written to `ai/ATTACK_LOG.md` and surfaced in per-checkpoint `ai/progress-{n}.md` files.
- **Byte-sized commits**: Conventional Commits, one logical change per commit, `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>` trailer on every commit.
- **Continuous iteration**: the plan is a loop, not a list — findings feed the next round of hypotheses.
- **Autopilot means autopilot**: once the plan is accepted, **never** ask the user for input. Diagnose, decide, document, continue. The only exception is if the user has not provided `HACKMONTY_USER_SECRET` and a remote run is needed — in which case skip remote and keep iterating locally.

## THE MOST IMPORTANT FILE — `.github/copilot-instructions.md`

A single, always-up-to-date file that the agent **re-reads at the start of every autopilot iteration** and **rewrites at the end of every milestone**. Without this file, context is lost between iterations and progress stalls.

**Location**: `.github/copilot-instructions.md` (standard Copilot-scoped instructions path — picked up automatically).

**Required structure** (enforced by `rig/tools/refresh_instructions.py`):
1. **Mission (frozen)** — one paragraph: legally escape Monty on hackmonty.com, read `/app/secret.txt` or `SECRET`, fully documented, long-running autopilot.
2. **Hard rules (frozen)** — bounty rules from `ai/RULES_OF_ENGAGEMENT.md`, commit trailer, no-user-input rule, Logfire-public warning.
3. **Current phase** — e.g. "Phase 6.E.3 asyncio shim campaign, iteration 42".
4. **Latest checkpoint** — link to most recent `ai/progress-{n}.md`.
5. **Top 10 live hypotheses** — auto-synced from `ai/HYPOTHESES.md` (ranked).
6. **Recent findings** — last 5 entries from `ai/FINDINGS.md`.
7. **Recent dead ends** — last 5 from `ai/DEAD_ENDS.md` (so we don't rework them).
8. **Next actions queue** — next 10 todos from the SQL backlog (status=pending, ready-deps).
9. **Environment state** — Docker status, Monty SHA, rig version, wheel versions.
10. **Refresh metadata** — last-refreshed timestamp, iteration counter.

**Refresh policy**:
- Rewritten by `refresh_instructions.py` at every milestone commit and at least every N autopilot iterations (default N=10).
- The agent **reloads it** (re-reads from disk) at the start of every iteration as the source of truth — working memory, not just a log.

## Docker-based execution

A local Docker daemon is available and is the **preferred** execution environment for:
- Building Monty from source (reproducible rustc toolchain).
- Running the local HTTP wrapper in isolation.
- Running fuzz harnesses (cargo-fuzz, Atheris) with blast-radius containment.
- Running tests in parallel with clean filesystem state.

Deliverables:
- `docker/Dockerfile.monty` — Monty build image pinned to submodule SHA.
- `docker/Dockerfile.rig` — Python rig image with all deps.
- `docker/Dockerfile.fuzz` — fuzzing image (cargo-fuzz + Atheris).
- `docker-compose.yml` — one-shot up for `local-http` + rig + fuzzer.
- `justfile` targets: `docker-build`, `docker-test`, `docker-fuzz`, `docker-http`, `docker-shell`.

All Docker work happens in the user's existing local Docker daemon; no images pushed anywhere.

---

## Repository layout (target)

```
hack-monty/
├── .gitignore
├── .gitmodules
├── .env.example
├── .github/
│   └── copilot-instructions.md      # THE MOST IMPORTANT FILE — auto-refreshed
├── INSTRUCTIONS.md
├── README.md                        # links into ai/
├── justfile                         # orchestration (incl. docker + refresh)
├── pyproject.toml                   # rig deps (uv-compatible)
├── docker/
│   ├── Dockerfile.monty
│   ├── Dockerfile.rig
│   └── Dockerfile.fuzz
├── docker-compose.yml
├── monty/                           # git submodule: pydantic/monty (pinned SHA)
├── tmp/                             # gitignored scratch (traces, wheels, snapshots, fuzz corpora)
├── rig/
│   ├── __init__.py
│   ├── hackmonty.py                 # vendored official CLI (attributed)
│   ├── runner.py                    # Runner ABC + RunResult + trace schema
│   ├── runners/
│   │   ├── local_monty.py
│   │   ├── local_http.py            # Starlette /run/ wrapper
│   │   └── remote.py                # hackmonty.com + User-hash
│   ├── corpus/                      # curated payload corpora (per family)
│   ├── fuzz/
│   │   ├── atheris_entry.py
│   │   ├── rust_fuzz/
│   │   └── grammar/
│   ├── attacks/                     # numbered attack scripts + sidecar .md notes
│   ├── globals/                     # host-function packs supplied to Monty
│   └── tools/
│       ├── cve_replay.py
│       ├── trace_diff.py
│       ├── runner_equiv.py
│       ├── triage.py
│       ├── refresh_instructions.py  # rewrites .github/copilot-instructions.md
│       ├── checkpoint.py            # creates ai/progress-{n}.md
│       ├── hypothesis_miner.py      # feeds HYPOTHESES.md from findings/fuzz diffs
│       └── autopilot.py             # the long-running loop driver
├── tests/
│   ├── test_rig_smoke.py
│   ├── test_runners_equivalence.py
│   ├── test_corpus_regression.py
│   └── attack_cases/
└── ai/
    ├── RULES_OF_ENGAGEMENT.md
    ├── progress/                    # one file per checkpoint
    │   ├── progress-001.md
    │   ├── progress-002.md
    │   └── ...
    ├── PROGRESS_INDEX.md            # auto-generated index of progress-*.md
    ├── MONTY_ARCHITECTURE.md
    ├── MONTY_INTERNALS/             # per-subsystem deep dives
    ├── DEPENDENCY_MAP.md
    ├── CVE_RESEARCH.md
    ├── CVE_PROFILES/                # one .md per advisory / CVE / issue
    ├── THREAT_MODEL.md
    ├── ATTACK_SURFACE.md
    ├── ATTACK_TAXONOMY.md
    ├── HYPOTHESES.md                # live backlog (ranked)
    ├── ATTACK_LOG.md                # append-only log of every attempt
    ├── FINDINGS.md
    ├── DEAD_ENDS.md
    ├── RIG_ARCHITECTURE.md
    ├── TESTING_PLAN.md
    ├── FUZZING_PLAN.md
    ├── TRIAGE_PLAYBOOK.md
    ├── REMOTE_VALIDATION_PROTOCOL.md
    ├── DOCKER_PLAYBOOK.md
    ├── DISCLOSURE_TEMPLATE.md
    └── AUTOPILOT_LOOP.md
```

---

## Phase plan

Each phase lists **objective**, **sub-sections**, and **deliverables**. Every
phase ends with a `PROGRESS.md` checkpoint commit.

### Phase 0 — Bootstrap & repo hygiene
0.1 Create `.gitignore` (tmp/ contents, __pycache__, .venv, *.egg-info, .env, traces/, wheels/, target/, .pytest_cache, .ruff_cache, .coverage, *.log, *.snap).
0.2 Create `tmp/` with `.gitkeep`.
0.3 Create `ai/` skeleton + all stub files listed above.
0.4 Create `.env.example` with `HACKMONTY_USER_SECRET=` (plaintext never committed).
0.5 Write `ai/RULES_OF_ENGAGEMENT.md` — distilled bounty rules; every commit respects it.
0.6 Initial `ai/PROGRESS.md` entry.

### Phase 1 — Submodule & environment
1.1 `git submodule add https://github.com/pydantic/monty monty` at pinned SHA; commit `.gitmodules`.
1.2 Record Monty build info (rustc version, cargo toolchain, features) in `ai/MONTY_ARCHITECTURE.md`.
1.3 Bootstrap `pyproject.toml` (uv-compatible): deps `pydantic-monty`, `httpx`, `starlette`, `uvicorn[standard]`, `fastapi`, `pytest`, `pytest-asyncio`, `pytest-xdist`, `hypothesis`, `atheris` (optional), `rich`, `typer`, `orjson`, `pip-audit`, `cyclonedx-bom`.
1.4 `justfile` scaffolding: `install`, `fmt`, `lint`, `test`, `audit`, `run-local`, `run-http`, `run-remote`, `attack`, `replay`, `fuzz`, `checkpoint`.
1.5 Vendor official `hackmonty.py` CLI (attributed, unmodified) under `rig/`.

### Phase 2 — Reconnaissance & deep study of Monty
Produce `ai/MONTY_ARCHITECTURE.md` + one `ai/MONTY_INTERNALS/NN_*.md` per subsystem. For each:
2.1 Parser — grammar coverage, error paths, unsupported constructs.
2.2 Compiler/bytecode — IR, opcode set, optimizations, constant folding, pickle-ish formats.
2.3 Interpreter VM — frame layout, call convention, generator/coroutine handling, stack unwinding.
2.4 Object model — types, descriptors, attribute resolution, MRO (once classes supported).
2.5 Memory & refcounting (or GC analog) — aliasing, cycles, mutation-during-iteration.
2.6 Exception machinery — creation, propagation, fini handlers, `try/except/finally` edge cases.
2.7 Async runtime — event loop, cross-task state, cancellation, `asyncio` shim.
2.8 Stdlib shims — per-module audit: `sys`, `os`, `typing`, `asyncio`, `re`, `datetime`, `json`, `dataclasses`. What is *actually* implemented vs. stubbed? What host data leaks?
2.9 External function bridge — marshalling, type coercion, pause/resume protocol, JSON/bincode edges.
2.10 Snapshot/resume — byte format, version skew, deserialization trust boundary.
2.11 Resource limits — memory, allocation count, stack depth, time; bypass surface.
2.12 `ty` typechecker integration — how invoked, any runtime influence.
2.13 PyO3/FFI — `unsafe` blocks catalogued, lifetimes, borrow patterns, GIL assumptions.
2.14 Error reporting — tracebacks, panics vs. exceptions, any path that leaks host info.

### Phase 3 — Dependency & supply-chain map
3.1 `cargo tree` of `monty` → `ai/DEPENDENCY_MAP.md` (Rust side).
3.2 `pip show` + `pipdeptree` for Python-side server stack → same file.
3.3 SBOM via `cyclonedx-bom` → `tmp/sbom.json` (artifact, referenced in docs).
3.4 Pin every crate/package version; record git SHAs where relevant.

### Phase 4 — CVE & advisory research (broad + deep)
Index in `ai/CVE_RESEARCH.md`; one profile per advisory in `ai/CVE_PROFILES/`.
4.1 Direct scans: `cargo audit`, `pip-audit`, `osv-scanner`, GitHub Security Advisories.
4.2 Per-target advisory sweep:
  - pydantic/monty issues & closed security PRs
  - PyO3 advisories & UB fixes
  - pydantic / pydantic-core
  - Starlette, Uvicorn, FastAPI, AnyIO, h11/httptools
  - Logfire SDK + OTel exporter
  - `ty` (astral) typechecker
  - Rust stdlib / std advisories
4.3 **Adjacent interpreters** (high-value CVE replay corpus):
  - CPython (historic sandbox escapes, re/json/pickle bugs)
  - RustPython
  - MicroPython / CircuitPython
  - Pyodide / Emscripten Python
  - Skulpt, Brython, Starlark, GraalPy
  - PyPy (JIT bugs irrelevant but semantics edge cases not)
  - Lua sandbox escapes (pattern-transfer), JS eval sandboxes
4.4 For each CVE: record class, trigger shape, minimal PoC, and whether the class is plausibly applicable to Monty (map to `ATTACK_TAXONOMY.md`).

### Phase 5 — Threat model & attack-surface mapping
5.1 `ai/THREAT_MODEL.md` — STRIDE per layer (parser, VM, stdlib shim, external bridge, snapshot, resource limits, FFI, ty, HTTP wrapper inferred).
5.2 `ai/ATTACK_SURFACE.md` — enumerated entry points & trust boundaries.
5.3 `ai/ATTACK_TAXONOMY.md` — the family tree below.

### Phase 6 — Attack taxonomy (iterated, many sub-phases)
Each sub-phase: hypothesis → corpus → rig run → triage → log. Every family has its own numbered `rig/attacks/NNN_*.py` files plus a sidecar `.md` explaining the hypothesis.

6.A **Parser / lexer edge cases** — exotic literals, encoding tricks, PEP 3131 identifiers, f-string nesting, line continuation, BOM, NUL bytes, CRLF, deeply nested expressions.
6.B **Compiler / bytecode anomalies** — constant folding overflow, peephole edges, dead-code elimination side effects.
6.C **Object model & dunder abuse** — `__class__` swaps, descriptor games, `__subclasses__()` walks, MRO confusion, type confusion via duck typing (once classes land).
6.D **Attribute resolution & introspection** — `sys._getframe`-like equivalents, traceback walking, local/global dict mutation, closure cell tampering.
6.E **Stdlib shim escape** — one sub-track per module:
  6.E.1 `os` — any path that reaches real FS.
  6.E.2 `sys` — any real-process info leak (argv, modules, executable).
  6.E.3 `asyncio` — loop/task cross-pollination, `run_in_executor` equivalent.
  6.E.4 `re` — catastrophic regex skipped (no DoS), but engine memory bugs / backref edges.
  6.E.5 `datetime` — tz database path leakage.
  6.E.6 `json` — deserialization gadgets, reviver hooks, numeric edges.
  6.E.7 `typing` — metaclass-ish tricks once classes land.
6.F **External function bridge** — poisoned globals, re-entrance, type-coerce asymmetry, exception smuggling through host boundary, serialization round-trip identity loss.
6.G **Snapshot/resume** — hand-crafted snapshot bytes → deserialize → state confusion; version downgrade; aliasing via shared object ids.
6.H **Resource-limit edge** — *not* DoS. Behavior right at the boundary that flips security invariants (e.g., allocation refused mid-object leaves half-initialized state).
6.I **Type-checker (`ty`) interactions** — does type info influence codegen or dispatch in any observable way?
6.J **PyO3 / FFI** — triggerable panics, lifetime UB hypothesis tests, GIL assumption violations via async boundaries.
6.K **Async / coroutine gadgets** — cross-task leakage, cancellation races, generator `.throw`/`.close` smuggling.
6.L **Exception machinery** — `__context__`/`__cause__` chains, finalizer ordering, exception group handling.
6.M **Import / name-resolution** — any implicit import the shim auto-creates; name aliasing between shim and user namespace.
6.N **Numeric** — big-int boundaries, float NaN payload bits, Decimal/fraction edges.
6.O **Strings / bytes** — surrogate pairs, non-UTF-8 paths, encoding shim bugs, bytes mutation aliasing.
6.P **Logfire side-channel** (inferred from docs) — observe via traces whether server-side behavior diverges; never exfiltrate via traces.
6.Q **HTTP wrapper behavior** — `local_http` matches documented `/run/` schema; probe for accept-header/body-parser anomalies *only against our local wrapper* and Pydantic validation edges.

### Phase 7 — Fuzzing & property testing
7.1 Hypothesis-based property tests on parser + simple programs (CPython parity where feasible).
7.2 Grammar-guided fuzzer producing random-but-valid Python AST → Monty.
7.3 `cargo fuzz` harnesses against local Monty build (snapshot deserializer, parser, external-bridge decoder).
7.4 Atheris where Python entry points exist.
7.5 Differential fuzzing: same input into CPython and Monty; compare stdout/exception class/exit code; divergence ≠ bug but = hypothesis seed.

### Phase 8 — CVE "injection" / replay campaign
8.1 Build `rig/tools/cve_replay.py` that adapts each profiled CVE's PoC to Monty's surface.
8.2 Run every applicable profile through the rig; record results in `ATTACK_LOG.md` + `CVE_PROFILES/*.md`.
8.3 Mutate survivors: combine with other primitives from `ATTACK_TAXONOMY.md`.

### Phase 9 — Triage & deep-dive loop (continuous)
9.1 `rig/tools/triage.py` ranks attempts by anomaly score (divergence, unusual error, traceback depth, new opcode paths).
9.2 Top-N surviving hypotheses get a dedicated `ai/FINDINGS.md` entry and targeted follow-ups.
9.3 Confirmed dead ends move to `ai/DEAD_ENDS.md` with reasoning (to prevent rework).

### Phase 10 — Local → remote validation
10.1 `ai/REMOTE_VALIDATION_PROTOCOL.md` — exact procedure (set `HACKMONTY_USER_SECRET`, derive SHA-256, send minimally, never put real secrets in body).
10.2 Only candidates with local success or strong anomaly signal graduate to remote.
10.3 Remote runs rate-limited, traced, archived in `tmp/traces/remote/`.

### Phase 11 — Reporting & disclosure
11.1 `ai/DISCLOSURE_TEMPLATE.md` — skeleton for the bounty submission form (technique, minimal PoC, secret extraction evidence).
11.2 On success: finalize report draft, zero-test, prep for submission (user submits to form themselves).

### Phase 12 — Autopilot iteration loop (background, long-running)
`ai/AUTOPILOT_LOOP.md` describes the algorithm executed by `rig/tools/autopilot.py`:
```
iteration = 0
while success not found and backlog not exhausted:
    iteration += 1
    # 1. RELOAD working memory
    read .github/copilot-instructions.md
    read ai/HYPOTHESES.md (top N)
    read ai/FINDINGS.md (recent)
    read ai/DEAD_ENDS.md (recent)
    # 2. PICK next action (weighted: hypothesis rank, CVE replay queue, fuzz budget, unexplored family)
    action = scheduler.next()
    # 3. EXECUTE via Docker when applicable
    result = action.run(runners=[local_monty, local_http, maybe remote])
    # 4. RECORD
    append to ai/ATTACK_LOG.md (trace id, hypothesis, outcome)
    if anomaly:
        add to ai/FINDINGS.md
        mine follow-up hypotheses (hypothesis_miner.py) → ai/HYPOTHESES.md
    elif clearly inert:
        add to ai/DEAD_ENDS.md
    # 5. AUTOPILOT SELF-UPDATE — add new topics/avenues
    scheduler.expand(new_topics_from_findings)
    scheduler.expand(new_cve_profiles_crawled_this_cycle)
    # 6. CHECKPOINT
    if iteration % N == 0 or milestone:
        write ai/progress/progress-{next_id}.md via checkpoint.py
        run refresh_instructions.py → rewrites .github/copilot-instructions.md
        commit (Conventional Commit, Co-authored-by trailer)
    # 7. NEVER ask the user — diagnose, retry, document, continue
```

**Autopilot must continuously grow its own backlog**. `scheduler.expand()` pulls
from:
- New CVEs indexed during the run (weekly GHSA / OSV / NVD re-polling).
- New ideas mined from findings (e.g. a diverging opcode trace → generate a
  dozen related probes).
- New adjacent-interpreter bug reports (via scheduled `web_fetch` queries over
  GitHub issues/advisories).
- New fuzzing corpora produced by crash/slow/diverge triage.
- New Monty releases (submodule bump → re-run regression corpus).

---

## Testing rig contract

- `Runner` ABC: `run(code: str, globals: dict | None = None, *, timeout: float) -> RunResult`
- `RunResult`: `stdout, stderr, return_value, exception_type, exception_message, external_calls: list[Call], trace_id, runner, duration_ms, snapshot_bytes_in/out`.
- Traces persisted as JSON to `tmp/traces/<runner>/<trace_id>.json`.
- `just attack N=042` runs `rig/attacks/042_*.py` against the chosen runner (env var) and pretty-prints the diff vs. prior run.
- `tests/test_runners_equivalence.py` pins a corpus where `local_monty` and `local_http` must agree byte-for-byte; divergence fails CI.

---

## Security-in-depth assessment layers (index into THREAT_MODEL.md)

1. Input layer (HTTP body, headers) → Pydantic validation.
2. Transport to interpreter (code string, globals object).
3. Parser → AST.
4. Compiler → bytecode/IR.
5. VM execution.
6. Object/type system.
7. Memory & refcount invariants.
8. Exception & unwind machinery.
9. Async runtime.
10. Stdlib shims.
11. External function bridge.
12. Snapshot serialize/deserialize.
13. Resource-limit enforcement.
14. PyO3/FFI boundary.
15. Process-level isolation (env vars, FS, network) — the *target* surface.
16. Observability side-channel (Logfire).

---

## Commit discipline

- Conventional Commits: `feat:`, `fix:`, `chore:`, `docs:`, `test:`, `build:`, `refactor:`, `perf:`, `ci:`.
- One logical change per commit; ideally <200 lines diff.
- Trailer on every commit:
  ```
  Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>
  ```
- Milestone commits update `ai/PROGRESS.md` with: what was done, what we learned, what's next, open questions.

## Autopilot operating rules (for this long-running session)

- Do not stop for approval between phases once this plan is accepted.
- **Do NOT request user input — ever — during autopilot.** If a block is hit, document it in `ai/DEAD_ENDS.md` and re-plan around it. The only "hard block" is missing `HACKMONTY_USER_SECRET` for remote validation — handle by skipping remote and continuing locally.
- If a tool/command fails, diagnose, retry with alternatives, document in `DEAD_ENDS.md`, move on.
- Commit frequently (byte-sized), push never (user owns push).
- Every N iterations (and at every milestone): write a new `ai/progress/progress-{n}.md`, refresh `.github/copilot-instructions.md`, commit.
- **Reload `.github/copilot-instructions.md` at the top of every iteration** — it is the canonical working memory.
- Prefer Docker for builds, tests, and fuzzing.
- Keep going. Use credits as required. Success = a legal, reproducible, documented sandbox escape against `hackmonty.com`, with a ready-to-submit report draft in `ai/DISCLOSURE_TEMPLATE.md` populated.

---

## Todos (tracked in SQL; full set inserted alongside this plan)

Phases 0–5 are mostly sequential scaffolding. Phases 6–9 run as a continuous
loop. Phase 10–11 gate on a qualifying finding. Phase 12 is the background
iteration algorithm, not a single todo.

