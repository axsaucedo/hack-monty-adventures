# 15b — FS Overlay & Direct Backends (deep dive)

Files audited:
- `crates/monty/src/fs/mod.rs` (35 LOC)
- `crates/monty/src/fs/dispatch.rs` (231 LOC)
- `crates/monty/src/fs/direct.rs` (159 LOC)
- `crates/monty/src/fs/overlay.rs` (854 LOC — this one)
- `crates/monty/src/fs/common.rs` (238 LOC)
- `crates/monty/src/fs/overlay_state.rs` (161 LOC)

See `15_path_security.md` for the upstream `resolve_path` pipeline.

## Architecture

```
OS call → parse_fs_request → FsRequest(enum) → dispatch::execute
                                                │
                                                ├── ReadWrite / ReadOnly → direct::execute
                                                └── OverlayMemory(state) → overlay::execute
```

`FsRequest` is a tight closed enum (17 variants) — no open-ended op codes for the
sandbox to supply. Primary path extraction only accepts `MontyObject::Path` or
`MontyObject::String`. **No way to inject arbitrary bytes as a path.**

## Direct backend (`direct.rs`)

- Every request calls `resolve_path(path, mount_virtual, mount_host, mode)` first.
- Rename: `src` resolves under `ResolveMode::Lstat`, `dst` under `ResolveMode::Creation`,
  then `std::fs::rename(host_src, host_dst)`. Both paths are validated under boundary
  checks before the single syscall.
- Write paths funnel through `commit_write_bytes` quota accounting after the
  write succeeds (read-your-write accounting sound).
- Existence-style ops (`exists`, `is_file`, `is_dir`, `is_symlink`) swallow
  `MountError::Io(_, _)` → `false` (matches CPython `pathlib`). This swallow is
  scoped — other error classes (`InvalidMount`, security) still propagate.

**Notable**: `rename` only validates both endpoints under their own resolution
modes. The sandbox cannot create symlinks directly (no `symlink` op in
`FsRequest`), so the "rename a sandbox-created outbound symlink" attack is
blocked by a lack of primitive rather than by a check. If a future op ever
added symlink creation without adding target validation, this path would
become exploitable.

## Overlay backend (`overlay.rs`)

Overlay is copy-on-write in memory. `OverlayEntry` variants:

- `File(OverlayFile)` — sandbox-written bytes, stored in memory.
- `RealFileRef(OverlayFileRef)` — pointer to a real host file, captured
  during overlay-level operations. **This is the dangerous one** — it holds
  a `host_path: PathBuf` that subsequent reads dereference directly.
- `Directory { mtime }` — synthetic dir marker.
- `Deleted` — tombstone.

### The attack surface flagged in the previous deep dive was: "can the sandbox smuggle a `RealFileRef` whose `host_path` points outside the mount, so later reads bypass `resolve_path`?"

Paths where `RealFileRef` is created, and their guards:

1. **Overlay `rename` (isolated file/symlink)** at `overlay.rs:601-640`:
   - If source is a symlink: `reject_escaping_symlink(host_path, mount_host, vpath)?`
     before capture. **Guarded.**
   - If source is a regular file: `OverlayFileRef::from_host_path(resolved_host_path)`
     — `resolved_host_path` came from `resolve_path(..., Lstat)` which already
     ran `check_boundary`. **Guarded.**

2. **Directory rename capturing descendants** via `collect_real_descendants`
   at `overlay.rs:775-803`:
   - Explicit `if file_type.is_symlink() { continue; }` at line 801-803.
   - Comment: _"Defense-in-depth: explicitly skip symlinks so that a symlink
     pointing outside the mount boundary cannot be captured as an
     `OverlayFileRef` during a directory rename."_ **Guarded.**

3. **Read-through to real host file (`RealFileRef` path)** at lines 150, 171, 510:
   - Reads go directly to `file_ref.host_path` via `read_text_fs` / `read_bytes_fs`
     — no re-validation. This is safe **iff** `host_path` was validated at capture
     time, which items 1–2 ensure.

### Residual / non-obvious concerns

- **TOCTOU**: between `reject_escaping_symlink` (reads link target) and
  `OverlayFileRef::from_lstat` (stats the symlink itself), a concurrent
  filesystem change to the symlink target wouldn't matter because the
  stored `host_path` is the symlink path itself. When later read, the OS
  would resolve through the current target. So if the sandbox can somehow
  cause the symlink to be _repointed_ between capture and read, the
  subsequent read would traverse the new target.
  - Sandbox cannot `symlink()` — no primitive.
  - Sandbox cannot `open O_NOFOLLOW` — no primitive.
  - Host-process racers are out of scope (we can only attack via sandbox inputs).
  - **Verdict**: no sandbox-controlled TOCTOU window here.

- **Path-string canonicalization mismatch**: `resolve_path` operates on strings
  (`normalize_virtual_path` is lexical, then `canonicalize` for real modes).
  `rename`'s invalid-argument guard at line 643-652 uses `src_prefix = "{src_rel}/"`
  against the normalized `dst_rel`. String-level prefix compare on normalized paths.
  Probe: can unicode normalization or path-separator tricks let `dst_rel` evade
  `starts_with(src_prefix)` while still resolving inside? Normalization is already
  done, so unlikely, but worth a fuzz pass over pathological multi-codepoint
  separators and NFC/NFD tricks.

- **`collect_real_descendants` walks with `fs::read_dir`** — honours `file_type()`
  from `DirEntry` (which on Unix is from the directory entry, not a separate
  stat, so no second-syscall TOCTOU within a single walk). The comment calls
  out Windows differences but the honeypot runs on Linux (Render).

- **`ensure_parent_exists`** (called at rename start for `dst_rel`): creates
  an overlay `Directory` entry if the parent doesn't exist. Not a security
  issue per se, but it means an overlay can synthesize a virtual parent dir
  tree that masks a real-host one without the sandbox ever having done a real
  `mkdir`. Worth probing for state-confusion between overlay virtual dirs and
  real host dirs with the same name (e.g. iterdir merging, stat reporting).

- **`iterdir_fs` merge semantics**: `list_visible_real_dir_entry_names`
  (in `common.rs`) must exclude `Deleted` tombstones and also avoid double-
  reporting when overlay + real host both have an entry. Flagged for a
  dedicated read pass.

## Strength assessment

The overlay symlink attack surface specifically called out in the upstream
warning comment is **thoroughly guarded** — both the isolated-rename path and
the directory-rename descendant walk have explicit symlink rejection. This
contradicts my Phase 2 first-pass assumption that it was a soft spot.

**Updated ranking of FS-layer leads (weakest→strongest):**

1. Overlay iterdir/stat merge semantics when real-host entry shares name
   with overlay `Deleted` or vice versa (unproved, needs reading).
2. Overlay `ensure_parent_exists` → virtual-dir masking leading to state
   confusion in a follow-up op (unproved).
3. Unicode normalization edges on `dst_rel.starts_with(src_prefix)`
   boundaries during rename (fuzz-probe).
4. Original "outbound symlink rename" lead — **refuted** by code audit.

## Next actions

- Read `crates/monty/src/fs/common.rs` end-to-end to audit quota handling,
  `list_visible_real_dir_entry_names`, and `format_child_path`.
- Read `overlay_state.rs` to confirm `OverlayState::get`/`remove`/`prefix_iter`
  semantics and whether any path mutates a `RealFileRef.host_path`.
- Fuzz: grammar-guided rename campaign against local overlay runner
  (once `LocalMontyRunner` is wired to `PyMonty`).
