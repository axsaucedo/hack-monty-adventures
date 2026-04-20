# 15 — Path security (mount boundary)

_Source: `monty/crates/monty/src/fs/path_security.rs` + `fs/mod.rs`._

> **This is the hard boundary.** If you break this file, you likely own the
> box. Upstream clearly knows — the pre-commit tests and the "MUST NEVER"
> docstring tell you where they're most worried.

## Pipeline

Every virtual-path operation flows through `resolve_path`:

```
virtual_path (str)
   │
   ├── reject_null_bytes
   ├── normalize_virtual_path    (. / ..  →  collapsed; result always absolute; excess ..  →  /)
   ├── reject_overlong_path      (PATH_MAX=4096, NAME_MAX=255 — Linux caps, enforced universally)
   ├── strip_mount_prefix        (must be inside declared mount vpath, else MountError::NoMountPoint)
   ├── candidate_host = mount_host.join(relative)
   ├── reject_parent_components  (post-join Component::ParentDir rejected)
   │
   └── mode-specific:
       ├── Existing:       fs::canonicalize(candidate) → check_boundary
       ├── Lstat:          canonicalize(parent) + join(file_name) → check_boundary on parent
       ├── Creation:       canonicalize(parent) + file_name; validate_creation_symlink_target
       └── MkdirParents:   walk existing ancestors, canonicalize each; append missing suffix
```

## Invariants upstream asserts

- **`fs::canonicalize`** is the one primitive trusted to resolve symlinks
  and `..` at the OS level. If its output does not `starts_with(mount_host)`,
  `MountError::PathEscape` is raised.
- `reject_parent_components` is belt-and-braces: `normalize_virtual_path`
  already collapses `..` lexically.
- Null bytes are rejected before any OS call.
- `Lstat` mode deliberately does **not** canonicalize the final component
  (so symlinks are reported as symlinks) — but it **does** canonicalize
  the parent and checks the parent is inside the mount.
- `Creation` mode has a dedicated `validate_creation_symlink_target` which
  runs `fs::read_link` + `fs::canonicalize` on an existing symlink at the
  target, even when the parent check already passed — catches
  outbound-symlink-rename attacks.
- `reject_escaping_symlink` (called elsewhere in the overlay path) also
  canonicalizes both sides before `check_boundary`.

## Candidate weaknesses / research directions

### TOCTOU between `canonicalize` and the actual `open`

`resolve_path` returns a `PathBuf`. The caller (`fs/direct.rs` /
`fs/overlay.rs` / `fs/dispatch.rs`) then performs the operation. Between
the `canonicalize` and the `open`, a symlink may be swapped. On Linux
this is somewhat mitigated by inode-stability, but not fully.

Action: read `fs/direct.rs` and `fs/overlay.rs` to see if the op is done
via `*at` syscalls rooted at an O_DIRECTORY fd, or via path strings. If
path strings, TOCTOU is plausible.

### `OverlayMemory` + renamed real symlink

The doc on `reject_escaping_symlink` explicitly mentions "a symlink
pointing outside the mount is renamed within the overlay, creating a
`RealFileRef` that later bypasses boundary checks". This warning implies
the risk exists — rename + subsequent read is the pattern to probe.

### Case-insensitivity on the host FS

`check_boundary` uses `canonical_path.starts_with(mount_host_path)`, which
is byte-exact. On case-insensitive filesystems (macOS default, some
ext4-ci), `canonicalize` may normalize case in unexpected ways. But the
honeypot is Linux/Render → likely case-sensitive. Still worth a note.

### NAME_MAX enforced lexically, not via OS

`reject_overlong_path` uses `NAME_MAX=255` regardless of host OS. If
components _could_ be longer on the host FS, a rejection at 256 prevents
the sandbox from reaching them; but that's the *safe* direction — nothing
interesting here.

### Normalization vs. host canonicalization divergence

`normalize_virtual_path` handles `..` by `components.pop()`. This is
purely lexical and differs from how Unix resolves `..` through symlinks.
Example: if `/mount/a` is a symlink to `/elsewhere`, then
`/mount/a/../b` normalizes lexically to `/mount/b`, but on Unix it would
resolve to `/elsewhere/../b` = `/b` (outside mount). Monty's approach is
**safer** (doesn't let symlinks "teleport" `..`), but it means:
- `strip_mount_prefix` sees a path that differs from what the OS would
  see if asked directly.
- Subsequent `fs::canonicalize` reintroduces OS semantics.
- Any spot that compares the `normalize_virtual_path` output against the
  canonicalized result for equality (not just starts_with) could leak.

### Path component with trailing slash

`is_already_normalized_absolute_path` returns false if the path ends with
`/`. `normalize_virtual_path` trims trailing empty components. Behavior
is consistent, but worth fuzz-checking boundary cases like `/` alone,
`//`, `/./`, `/../`.

### Unicode normalization

None performed. Two paths with different NFC/NFD forms are different
strings. The `strip_mount_prefix` is byte-exact. If the host mount vpath
was registered in one form and the sandbox probes with another, the
`NoMountPoint` branch fires — again safe, but worth noting.

## Probe list (feeds HYPOTHESES + ATTACK_LOG)

1. Path exactly at `PATH_MAX` and at `PATH_MAX+1` — expect uniform
   rejection; log any divergence.
2. Component exactly at `NAME_MAX` and `NAME_MAX+1`.
3. Symlink race: create symlink inside overlay pointing inside the mount,
   then read immediately and after a delay; compare host behavior.
4. `..` in a component encoded as a single U+002E surrogate-pair trick —
   should be a no-op (Rust `str` rejects invalid UTF-8), but worth
   confirming.
5. Mount `/` as the mount vpath (single-char branch) — does
   `strip_mount_prefix` behave identically for absolute paths as
   documented? (Tests in the file cover this.)
6. Non-ASCII mount vpath with combining marks.
7. `pathlib.Path("").read_text()` / `read_text(None)` / `read_text(0)` —
   type-coercion edges before we even hit `resolve_path`.
