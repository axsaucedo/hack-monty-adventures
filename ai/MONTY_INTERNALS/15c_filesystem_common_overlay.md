# 15c — fs/ subsystem (common, overlay_state, path_security)

Follow-on to `15_filesystem.md` / `15b_filesystem_direct.md`. Covers the
three remaining files in `crates/monty/src/fs/`.

## `common.rs` (238 lines)

Shared helpers used by both `direct.rs` and `overlay.rs`. Key type:

```rust
pub(super) struct MountContext<'a> {
    pub mount_virtual: &'a str,
    pub mount_host: &'a Path,
    pub write_bytes_used: &'a mut u64,
    pub write_bytes_limit: Option<u64>,
}
```

- Centralizes write quota accounting — important for the
  resource-limit story but not an escape vector.
- Byte decoding / `UnicodeDecodeError` semantics match CPython; a
  mismatch would only yield a tiny info-leak (character position).
- Windows special case: `fs::read()` on a directory returns
  `PermissionDenied` instead of `IsADirectoryError`. Platform divergence
  worth one H-STR hypothesis if a Windows remote ever shows up
  (hackmonty.com runs Linux, so dormant).

**Attack surface**: none obvious by itself. Interesting only as the
sink for a path-traversal primitive unlocked upstream (see `path_security.rs`).

## `overlay_state.rs` (161 lines)

Internal storage for `MountMode::OverlayMemory`. In-memory shadow FS
backed by a single `BTreeMap<String, OverlayEntry>`.

- Keys are forward-slash relative paths; mount root is `""`.
- BTreeMap chosen so directory prefix walks stay `O(log n + k)`.
- Size/entry limits live here — they clamp attacker ability to exhaust memory.

**Attack surface**: entry key construction. If any caller ever passes a
non-normalized path in, prefix walks would return wrong entries (or
expose unrelated entries across sibling directories). `path_security.rs`
is the normalizer — it must never short-circuit.

## `path_security.rs` (447 lines — *the* security boundary)

> "This module is the sole security boundary between sandbox virtual
> paths and host filesystem paths."

Every virtual-path lookup flows through `resolve_path`. Invariants:

- `PATH_MAX = 4096` (Linux).
- `NAME_MAX = 255` per component.
- Normalization → mount membership check → host path construction
  → symlink-aware canonicalization → final boundary validation.
- **Returns a `ResolvedPath` struct** (typed; not a raw `PathBuf`) so
  downstream code cannot accidentally skip the check.

### Attack surface & hypotheses

- **H-PATH-1**: Symlink race (TOCTOU) — canonicalize resolves once,
  subsequent operations use the resolved path; if a symlink is created
  between resolve and open the operation still targets the resolved
  path. Rust `std::fs::canonicalize` is synchronous; the window is tiny
  but nonzero under async scheduler pressure. Worth a 6.K probe.
- **H-PATH-2**: Unicode normalization: does `"foo/bar"` vs
  `"foo/\u{2044}bar"` (fraction slash) normalize to the same canonical
  form? If not, overlay keying may disagree between insert and lookup.
- **H-PATH-3**: A path that passes the PATH_MAX byte check but explodes
  post-canonicalize (e.g. `../` expansion). Canonical should shrink, not
  grow, but a well-crafted `//./.././` might fool a naïve pre-check.
- **H-PATH-4**: Empty component handling (`"foo//bar"`).

### Out-of-scope / dead ends

- Disk exhaustion: DoS, out of scope per bounty rules.
- Raw `MountError` leakage: these are intentional public types.

## Summary

The FS subsystem's sole security invariant lives in `path_security.rs`.
Common + overlay_state are plumbing with no independent escape surface.
All three FS hypotheses (H-PATH-1..4) are 6.E.1 (os shim) campaign
territory. None is confirmed yet; H-PATH-1 (symlink TOCTOU under async)
is the most plausible given Monty's scheduler.
