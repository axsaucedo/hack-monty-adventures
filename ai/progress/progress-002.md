# Progress 002 — Phase 1 complete: env, rig scaffold, Docker, CLI vendored

**Iteration range**: 0 → ~10 (bootstrap commits).
**Commits since progress-001**: 9 (all byte-sized, Conventional Commits).

## What landed

| Commit | Scope |
| ------ | ----- |
| `docs(ai): flesh out MONTY_ARCHITECTURE.md…` | Full first-pass architecture from submodule source. |
| `build: add pyproject.toml and scaffold…`    | uv-compatible project, rig/ + tests/ package skeletons. |
| `build: add justfile for rig orchestration`  | install/fmt/lint/test/attack/autopilot/docker targets. |
| `build(rig): vendor official hackmonty.py CLI` | Upstream gist vendored verbatim with provenance note. |
| `build(docker): add Dockerfile.monty`        | Multi-stage reproducible Rust build of monty-cli. |
| `build(docker): add Dockerfile.rig`          | Python 3.12 image for rig + tests + uvicorn wrapper. |
| `build(docker): add Dockerfile.fuzz`         | cargo-fuzz + Atheris nightly image. |
| `build(docker): add docker-compose.yml…`     | monty/rig/http/fuzz services, profile-scoped, loopback-only. |
| `docs(ai): populate DOCKER_PLAYBOOK.md…`     | Full playbook: images, profiles, env, mounts, security, troubleshooting. |

## What we learned

- Monty submodule pin: `4a942bb6ad9d4fe84a48a59fb87d671aea74e04f`. 9-crate
  workspace, Rust 2024, rustc 1.90. `monty-cli` is the default workspace
  member but the PyPI wheel is `monty-python` (PyO3).
- Key external git pins in the workspace: ruff parser @
  `6ded4bed1651e30b34dd04cdaa50c763036abb0d`, ty (astral) same rev,
  salsa @ `53421c2f…`. These are attack-surface-relevant (any known
  upstream bug in a pinned rev is a candidate).
- `crates/monty/src/fs/mod.rs` declares the core security invariant:
  _"The monty runtime MUST NEVER read, write, or obtain any information
  about any file or directory outside the specific directory that is
  mounted."_ This invariant is enforced by `path_security::resolve_path`.
- Heap aliasing is protected by compile-fail tests
  (`cfg(heap_reader_compile_fail_test_*)`), so upstream is clearly
  conscious of memory-safety risks at the interpreter boundary.

## Top-10 attack surfaces (initial ranking)

1. `fs/path_security.rs` — symlinks / canonicalization / TOCTOU.
2. `modules/os.rs` — any env var leak (bounty target: `SECRET`).
3. `modules/json/` + jiter — deserialization gadgets.
4. `modules/re.rs` + fancy-regex — backref engine edges.
5. `types/long_int.rs` + num-bigint — allocation boundaries.
6. `fstring.rs` parser — nested + encoding tricks.
7. Error reporting / traceback — host path leaks.
8. Snapshot / postcard deserializer.
9. Heap guards at FFI boundary.
10. `monty-python` PyO3 surface.

## Open questions for Phase 2

- Does the `ty` typechecker observe/influence runtime dispatch, or is it
  purely advisory? (File: `crates/monty-type-checking/…`.)
- How does the external function bridge marshal exceptions across the
  host boundary? Can a host-raised `Exception` be reconstructed by
  sandboxed code to preserve structured data?
- What's the exact byte format of snapshots produced by `MontyRepl`,
  and does `postcard` reject malformed extra bytes?

## Next

- **Phase 2** per-subsystem deep dives under `ai/MONTY_INTERNALS/`.
  Start with `05_memory_refcount.md` (heap aliasing — security-critical),
  then `09_external_bridge.md` and `08_stdlib_shims.md` (closest to
  bounty targets), then `01_parser.md` (coverage) and the rest.
- In parallel, start Phase 3 dependency map (cargo tree + pip tree).
- Write the minimal Runner ABC in `rig/runner.py` and `rig/runners/local_monty.py`
  so attacks can be iterated manually (user wants fast manual iteration
  as a prerequisite to autopilot).

## Risk / safety check

- No library source modified. ✅
- No remote traffic yet. ✅ (Remote work gated on `HACKMONTY_USER_SECRET`.)
- No PRs pushed upstream. ✅
- Commits have `Co-authored-by: Copilot` trailer. ✅
