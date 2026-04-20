# Copilot Instructions — Hack Monty

> **READ THIS FIRST, EVERY ITERATION.** This is the canonical working memory
> for the long-running autopilot. It is rewritten at every milestone and every
> `AUTOPILOT_CHECKPOINT_EVERY` iterations (default 10). If something here
> conflicts with in-memory assumptions, **this file wins** — re-read it.

_Last refreshed: Phase 2 ~1/3 complete + Phase 3 done + Phase 4 (Rust) done. Autopilot iteration ~30._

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

**Phase 2 — Reconnaissance & subsystem deep dives (ongoing, 5/15).**
Phase 3 (dep map) **done**. Phase 4 Rust scan **done**. Phase 4 Python scan
and adjacent-interpreter corpus pending.

Phase 2 deep-dives complete (first pass): `08_stdlib_shims`,
`09_external_bridge`, `10_snapshot_resume` (★ top lead), `15_path_security`,
`15b_fs_overlay_and_direct`.

Next: wire `LocalMontyRunner` to `PyMonty` → unblock live runs of attacks
002-004; then `05_memory_refcount` + `04_object_model` to craft H-SNAP-1
payloads; then Python-side CVE scan.

## 4. Latest checkpoint

[`ai/progress/progress-004.md`](../ai/progress/progress-004.md) — snapshot
lead, dep map, Rust CVE sweep, 10 hypotheses seeded.

## 5. Top live hypotheses

(Full list in `ai/HYPOTHESES.md`; top 5 here.)

1. **H-SNAP-1** — postcard untrusted-deserialization via resume-echo. Snapshot
   wire uses SHA-256 not HMAC; attacker controls the bytes
   `load_snapshot(bytes)` runs on. Craft VM state that violates
   `Serialize`-side-only invariants. **Top priority.**
2. **H-EXT-1** — `dispatch_method_call` uses host `getattr(py_self, sandbox_supplied_name)`.
   Find an attribute name on any host-provided globals object whose call graph
   reaches `SECRET`.
3. **H-SNAP-2** — server matches resume payloads by `call_id` alone; swap
   `function_name`/`is_os_function` to credit OS call A's result into
   pending call B's frame.
4. **H-OS-1** — cheapest probe: `os.getenv("SECRET")` unconditionally yields
   to host; bounty hinges on whether honeypot pre-scrubs its env.
5. **H-FS-1** — overlay `iterdir`/`stat` merge with `Deleted` tombstones may
   leak host-side stat for hidden files.

## 6. Recent findings (tail of ai/FINDINGS.md)

- **F-0001** — external-bridge `getattr(function_name)` primitive (code review).
- **F-0002** — snapshot hash is SHA-256 not HMAC → attacker-writable wire
  (code review).
- **F-0003** — `os.getenv`/`os.environ` unconditional yield (code review).

## 7. Recent dead ends (tail of ai/DEAD_ENDS.md)

- **D-0001** — outbound-symlink rename in overlay: guarded by
  `reject_escaping_symlink` + defense-in-depth symlink skip in directory
  rename + no `symlink()` primitive in `FsRequest`.
- **D-0002** — RUSTSEC-2026-0013 (pyo3 native-subclass type confusion):
  dormant — Monty wheel does not enable `abi3`. Monitor only.
- **D-0003** — forge `OverlayState.RealFileRef` via resume echo: refuted —
  `OverlayState` and `MountTable` have no serde impls.

## 8. Next actions queue

1. **`p6-rig-wire-local-monty`** — wire `LocalMontyRunner` to `PyMonty` /
   `PyMontyRepl`. Blocks all live attack execution.
2. **`p2-object-model`** — `object.rs`/`heap.rs`/`heap_data.rs` → 04 + 05
   MONTY_INTERNALS docs. Needed to craft H-SNAP-1 payloads.
3. **`p2-common-audit`** — `fs/common.rs` iterdir/merge audit → resolve
   H-FS-1.
4. **`p2-pyo3-ffi-audit`** — catalogue every `unsafe` block in
   `monty-python/` → `13_pyo3_ffi.md`.
5. **`p6-snapshot-forger`** — rig tool: capture/mutate/replay snapshot
   bytes. Engine for H-SNAP-1 + H-SNAP-2 live tests.
6. **`p3-pip-audit`** + **`p3-sbom`** — Python-side CVE + SBOM.
7. **`p4-cve-adjacent`** — CPython / RustPython / Pyodide / Skulpt / Starlark
   CVE corpus → `CVE_PROFILES/`.
8. **`p5-threat-model`** — populate `THREAT_MODEL.md` (STRIDE per layer).

## 9. Environment state

- OS: Darwin (user's local machine). Docker available (images not yet built).
- Monty submodule SHA: `4a942bb6ad9d4fe84a48a59fb87d671aea74e04f`.
- Rust toolchain: rustc 1.90+, Rust 2024 edition, cargo 1.95.0.
- Rust fetches require `CARGO_NET_GIT_FETCH_WITH_CLI=true` for ruff/ty git
  deps (tested in this environment).
- Rig Python: 3.12.4 (`~/.pyenv/…`). `pydantic-monty` not installed
  globally; rig imports lazily.
- `HACKMONTY_USER_SECRET`: assumed absent → skip remote, keep going locally.
- Official CLI vendored at `rig/hackmonty.py` (do not edit in place).
- `cargo-audit` installed locally (v0.22.1); `pip-audit` / `osv-scanner`
  not yet installed — do so from `pyproject.toml` dev group.

## 10. Refresh metadata

- Iteration counter: ~30.
- Next checkpoint: `progress-005` after ~10 more iterations or when any of
  H-SNAP-1 / H-EXT-1 / H-OS-1 produces a live run result.
- Refresh script: `rig/tools/refresh_instructions.py` — not yet implemented;
  this file is hand-refreshed for now.

---

### Reminders for the agent running autopilot

- Read `ai/RULES_OF_ENGAGEMENT.md` and this file at the start of every
  iteration.
- Prefer Docker for builds/tests/fuzzing once images are built.
- Append every attack attempt to `ai/ATTACK_LOG.md`.
- Anomalies → `ai/FINDINGS.md` + new hypotheses in `ai/HYPOTHESES.md`.
- Confirmed inert classes → `ai/DEAD_ENDS.md` with mechanism-level reasoning.
- Every 10 iterations (or milestone): new `ai/progress/progress-{n}.md`,
  rewrite this file, commit.
- **Do not ask the user anything. Do not stop.**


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
