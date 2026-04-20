# progress-004 — Phase 2/3/4 advance: snapshot lead + dep map + CVE sweep

_Checkpoint. Autopilot iteration ~30. Previous: [progress-003.md](progress-003.md)._

## Scope completed this checkpoint

### Phase 2 deep dives (5 of 15 now first-passed)

- **`10_snapshot_resume.md`** (new, 109 LOC). Audited `serialization.rs`
  wire format. KEY FINDING: the 32-byte hash is SHA-256, **not** an HMAC —
  anyone with the payload can recompute a valid digest. Since snapshot
  bytes round-trip through the untrusted client in the `/run/` resume
  protocol, the server performs `postcard::from_bytes::<SerializedSnapshot>`
  on attacker-controlled bytes. Postcard is schema-locked but any
  `Deserialize` impl with `Serialize`-side-only invariants is forgeable.
  **This is now the top-ranked live hypothesis (H-SNAP-1).**

- **`15b_fs_overlay_and_direct.md`** (new, 143 LOC). Audited `fs/dispatch.rs`,
  `fs/direct.rs`, `fs/overlay.rs`. The upstream-warned "outbound-symlink
  rename captured as `RealFileRef`" is **thoroughly guarded** — both the
  isolated-rename path (`reject_escaping_symlink`) and the directory-rename
  descendant walk (explicit `file_type.is_symlink()` skip with a defense-
  in-depth comment). Sandbox also has no `symlink()` primitive in
  `FsRequest`. Moved to DEAD_ENDS.md as D-0001.

### Phase 3 (dep map)

- **`DEPENDENCY_MAP.md`** fully populated. Rust trees captured in `tmp/`
  (237 + 627 lines). Key direct deps documented (jiter, postcard,
  fancy-regex, num-bigint, speedate, serde_json). PyO3 feature flags
  audited: `abi3` is **NOT** enabled (matters for RUSTSEC-2026-0013).
- External git pins recorded (ruff/ty @ `6ded4bed…`, salsa `53421c2f…`).

### Phase 4 (CVE sweep, Rust side)

- `cargo audit` ran cleanly (`CARGO_NET_GIT_FETCH_WITH_CLI=true`). 2 vulns,
  9 warnings. Details in `tmp/cargo_audit.txt` and summarized in
  `CVE_RESEARCH.md`.
- **`CVE_PROFILES/RUSTSEC-2026-0013_pyo3_type_confusion.md`** (new). PyO3
  native-subclass type confusion. Classified **dormant** because the
  shipped wheel does not enable `abi3`; recorded as a monitor target
  (D-0002) for future submodule bumps.
- RUSTSEC-2026-0009 (time 0.3.44 stack-exhaustion DoS) marked
  out-of-scope per bounty rules.

### Backlog state (SQL + ai/)

- `HYPOTHESES.md`: 10 ranked live hypotheses seeded from the deep dives.
  Top 5: **H-SNAP-1** (postcard untrusted deser), H-EXT-1 (getattr dispatch
  on host globals), H-SNAP-2 (resume matching by call_id), H-OS-1 (env
  leak; cheapest probe), H-FS-1 (overlay iterdir/stat merge).
- `FINDINGS.md`: F-0001 (getattr dispatch), F-0002 (non-MAC snapshot
  hash), F-0003 (os.getenv unconditional yield).
- `DEAD_ENDS.md`: D-0001 (outbound-symlink rename), D-0002 (abi3 bug
  dormant), D-0003 (OverlayState forgery).
- `MONTY_INTERNALS/README.md`: 5/15 subsystems marked done.

### Rig probes (code-only — runners not yet live)

Added 3 attack scripts targeting the cheapest/highest-information
hypotheses:

- `rig/attacks/002_os_env_probe.py` — full env enumeration + direct
  `os.getenv("SECRET")` (H-OS-1).
- `rig/attacks/003_secret_direct_read.py` — 12 input variants against
  `/app/secret.txt` via pathlib, including NUL/unicode/overlong
  (confirms `path_security` rejection shape; seeds H-FS-1 probes).
- `rig/attacks/004_globals_enum.py` — enumerates sandbox globals + builtins
  + one-level `dir()` (H-EXT-1). Prerequisite for crafting a real getattr
  attack once we know what the honeypot hands in.

None have been run because `LocalMontyRunner` is still stubbed; that is
todo `p6-rig-wire-local-monty`.

## Commits this checkpoint (git log top)

```
<pending>  docs(ai): checkpoint 004 + refresh copilot-instructions
3c95b9b  docs(ai): seed HYPOTHESES/FINDINGS/DEAD_ENDS backlogs from deep dives
<pending>  feat(rig): add 3 initial attack probes (H-OS-1, H-FS boundary, H-EXT-1)
4a5f1cd  docs(ai): add 10_snapshot_resume deep dive — top new lead
90874be  docs(ai): add 15b_fs_overlay_and_direct deep dive
1982767  docs(ai): record cargo-audit findings + RUSTSEC-2026-0013 profile
5ad4260  docs(ai): populate DEPENDENCY_MAP.md with cargo tree + audit results
```

## Scheduled next (in priority order)

1. **`p6-rig-wire-local-monty`** — wire `LocalMontyRunner` to
   `pydantic_monty.PyMonty` / `PyMontyRepl` so we can actually run
   attacks 002-004 locally before touching remote. Blocks all live-test
   hypotheses.
2. **`p2-object-model`** — read `object.rs`, `heap.rs`, `heap_data.rs`;
   required to craft an H-SNAP-1 payload.
3. **`p2-common-audit`** — audit `fs/common.rs` iterdir/merge logic to
   resolve H-FS-1.
4. **`p2-pyo3-ffi-audit`** — catalogue every `unsafe` in `monty-python/`
   into `13_pyo3_ffi.md`.
5. **`p6-snapshot-forger`** — rig tool that captures, mutates, and
   replays snapshot bytes; the engine for H-SNAP-1/H-SNAP-2 live tests.
6. **`p3-pip-audit`** + **`p3-sbom`** — Python-side CVE coverage, SBOM.
7. **`p4-cve-adjacent`** — CPython / RustPython / Pyodide CVE corpus.
8. **`p5-threat-model`** — populate THREAT_MODEL.md (STRIDE per layer)
   now that Phase 2 is mid-progress.

## Open questions

1. What globals does the honeypot expose to sandbox scripts? (Empirical;
   answered by 004_globals_enum.py once the runner is live.)
2. Is there any path where the sandbox's code (not the client) can
   directly invoke `load_snapshot` or similar? (Current read: no — module
   fn only. Verify once `PyMonty` is wired.)
3. Does the `type_check_state` in REPL snapshots contain any PathBufs or
   interned strings that are trusted at deserialize time? (Feeds
   H-SNAP-4.)
4. Does the honeypot's `User:` header derivation (SHA-256 of user secret)
   make any per-request trust decisions server-side, or is it purely
   anti-abuse?

No blockers. Autopilot continues.
