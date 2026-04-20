# Dead Ends

Things proven not to work, **with reasoning**. Kept so autopilot does not
rework them.

Format:
```
## D-NNNN · <family>
Hypothesis: <what we tried>
Why it failed: <mechanism-level explanation — not just "didn't work">
Attempt refs: A-NNNN, A-NNNN
Ruled out on: local_monty | local_http | remote
```

---

## D-0001 · fs overlay · outbound-symlink rename capture

Hypothesis: rename an outbound symlink inside an `OverlayMemory` mount so
the overlay captures it as a `RealFileRef { host_path: <outside-target> }`,
then read through the overlay to bypass `check_boundary`.
Why it failed: the sandbox has no `symlink()` primitive in `FsRequest`
(`crates/monty/src/fs/dispatch.rs`), so the precondition "sandbox creates
an outbound symlink" can't be met. Even if it could be, the overlay
`rename()` path at `overlay.rs:620-624` calls `reject_escaping_symlink`
before wrapping as `RealFileRef`, and the directory-rename descendant walk
at `overlay.rs:795-803` explicitly skips symlinks with a defense-in-depth
comment.
Attempt refs: n/a (refuted by code audit)
Ruled out on: static analysis
Reference: `ai/MONTY_INTERNALS/15b_fs_overlay_and_direct.md`

## D-0002 · CVE · RUSTSEC-2026-0013 direct applicability

Hypothesis: the pyo3 0.28.0 native-subclass type-confusion bug
(GHSA-47qc-857f-7w7f) is exploitable against the shipped `pydantic_monty`
wheel by instantiating `RuntimeSandboxError` (or similar subclass chain
rooted at `PyException`) from sandbox code.
Why it failed: the advisory requires the `abi3` feature + Python 3.12+.
`crates/monty-python/Cargo.toml` sets features = `["indexmap",
"generate-import-lib", "num-bigint"]` — no `abi3`. The vulnerable code
path is therefore not compiled in the shipped wheel. Reclassified as
**monitor-only**: re-check on every submodule bump.
Attempt refs: n/a (dormant, not exploitable today)
Ruled out on: static analysis + `grep -n "abi3" crates/monty-python/Cargo.toml`
Reference: `ai/CVE_PROFILES/RUSTSEC-2026-0013_pyo3_type_confusion.md`

## D-0003 · snapshot · forge `OverlayState.RealFileRef` via resume echo

Hypothesis: forge a `RealFileRef { host_path: "/app/secret.txt", ... }`
inside the snapshot payload sent in a `/run/` resume, so the overlay
backend dereferences it for a subsequent `read_text_fs` without going
through `resolve_path`/`check_boundary`.
Why it failed: `OverlayState` has no `Serialize`/`Deserialize` impls
(empty `grep -n "Serialize\|Deserialize" crates/monty/src/fs/overlay_state.rs`).
Neither does `MountTable`. The overlay state is rebuilt per-run
server-side and never crosses the snapshot wire. Untrusted-deserialization
surface on snapshots remains dangerous (see H-SNAP-1), but this specific
shape is refuted.
Attempt refs: n/a
Ruled out on: static analysis
Reference: `ai/MONTY_INTERNALS/10_snapshot_resume.md`


## D-0004 · globals · `builtins` is not importable

Hypothesis (pre-run): treat Monty's sandbox like CPython — walk
`import builtins; dir(builtins)` to enumerate callables, then look for
one that smuggles host state (a `__subclasses__` chain, a `type` with a
reachable `__code__`, etc.).
Why it failed: live run of `rig/attacks/004_globals_enum.py` under
`LocalMontyRunner` produces `ModuleNotFoundError: No module named 'builtins'`.
Monty's import system does not surface the `builtins` module at all —
consistent with its approach of providing identifier-resolved globals
rather than a CPython-style builtins dict. Only identifier-level access
(`len`, `type`, `range`, ...) is available.
Attempt refs: A-0003 (`rig/attacks/004_globals_enum.py`).
Ruled out on: live run (local_monty), 2025-session-30.
Reference: `ai/ATTACK_LOG.md#A-0003`

Follow-up: write `004b` that probes the live identifier space without
`import`; the inventory of `__builtins__` / `globals()` / magic names is
the real H-EXT-1 feed.

## DE-0001 — Classic CPython sandbox escape set (A-0006)

All five canonical tricks (`os.environ`, `open`, `__subclasses__`,
`getattr` chain, `sys._getframe`) fail with clean errors on Monty. Monty
does not expose `open`, does not populate `__subclasses__`, and
neutralizes `__class__` traversal. Do not re-run these verbatim; any
future attempt must combine one of these with a deeper primitive
(snapshot forgery, async race, path_security edge).
