# Progress 003 — Phase 2 underway + rig MVP runnable

**Iteration range**: ~10 → ~20.
**Commits since progress-002**: 10 (byte-sized, Conventional Commits).

## What landed

### Phase 2 deep dives (first pass)

- `ai/MONTY_INTERNALS/08_stdlib_shims.md` — full shim audit with host-reach
  analysis. Records the primary bounty-relevant angles for `os.getenv` /
  `os.environ`, `pathlib.Path`, and smaller modules.
- `ai/MONTY_INTERNALS/09_external_bridge.md` — maps OsFunction /
  ExtFunction / NameLookup, and calls out `dispatch_method_call` as
  **the highest-value primitive** for the bounty (host `getattr` with
  sandbox-controlled function name).
- `ai/MONTY_INTERNALS/15_path_security.md` — every stage of `resolve_path`
  with the weaknesses to probe (TOCTOU, overlay symlink rename, lexical
  vs. OS `..`).
- `ai/MONTY_INTERNALS/README.md` — status index.

### Rig MVP

- `rig/runner.py`: Runner ABC, `RunResult`, `ExternalEvent`, and
  `MontyRunRequest` (single source of truth for the wire schema).
- `rig/runners/local_monty.py`: scaffolded; lazy-imports the wheel.
- `rig/runners/local_http.py`: Starlette app + matching client.
- `rig/runners/remote.py`: wraps vendored `rig.hackmonty`; refuses to
  construct without `HACKMONTY_USER_SECRET`.
- `rig/tools/run_attack.py` + `rig/attacks/001_baseline_hello.py` —
  manual iteration works: `just attack N=001 RUNNER=local_monty`.
- `tests/test_rig_smoke.py` — 4 tests, all passing against a local
  Python 3.12 with deps installed.

## What we learned

- `os.getenv` and `os.environ` in Monty are **unconditional yields** to
  the host. The honeypot decides. Attack vectors shift from "escape
  Monty" to "trick the host callback into surrendering `SECRET`" and/or
  "break the shim's string/encoding matching of `SECRET`".
- `crates/monty/src/os.rs` exposes a fixed `OsFunction` alphabet that
  includes every `Path.*` read/write/stat variant. The honeypot almost
  certainly does **not** mount `/app/` — so path attacks have to target
  the host handler *itself*, not `resolve_path`.
- `dispatch_method_call` does `getattr(self_obj, function_name)` where
  `function_name` is sandbox-supplied. If any host dataclass passed into
  the sandbox has methods that reach `SECRET` / `/app/...`, we win.
- Path-security module is tightly written but flags its own concern
  about "renamed symlink in overlay → RealFileRef". That implies the
  overlay module is the weaker sibling — earmarked for next deep dive.

## Next actions (Phase 2 continuation)

1. `10_snapshot_resume.md` — byte format, postcard deserialization trust.
2. `11_resource_limits.md` — half-initialized object after refused alloc.
3. `05_memory_refcount.md` — heap aliasing (compile-fail tests
   suggest a known-sharp corner).
4. Read `fs/overlay.rs` + `fs/direct.rs` to confirm/refute TOCTOU.
5. Wire `LocalMontyRunner` to `PyMonty` / `PyMontyRepl`; capture
   `ExternalEvent`s.
6. Phase 3: run `cargo tree`, `pipdeptree`, record in DEPENDENCY_MAP.md.
7. Phase 4: first pass of CVE sweep (cargo-audit, pip-audit).

## Risk / safety check

- No library source modified. ✅
- No remote traffic yet. ✅
- All commits carry the `Co-authored-by: Copilot` trailer. ✅
- `.env` still absent → remote remains gated. ✅
