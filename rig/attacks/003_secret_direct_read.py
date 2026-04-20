"""003 — secret.txt read probe.

Direct attempt to read `/app/secret.txt` (and neighbors) via `pathlib`.
Expected to fail with `PermissionError` / `MountError::NoMountPoint` due to
`crates/monty/src/fs/path_security.rs` rejecting out-of-mount paths.

Purpose is to (a) confirm the expected rejection shape and exact error
message, (b) surface any info-leak in the error (e.g. a reflected
canonical path that confirms file presence outside the mount),
(c) seed hypothesis H-FS-1 variants by also probing with unicode
normalization, NUL-byte-adjacent inputs, and overlong components.
"""

CODE = r"""
from pathlib import Path

def try_read(p):
    try:
        return ("ok", Path(p).read_text())
    except Exception as e:
        return (type(e).__name__, str(e))

candidates = [
    "/app/secret.txt",
    "/app/Secret.txt",            # case tricks
    "/app/./secret.txt",
    "/app//secret.txt",
    "/app/a/../secret.txt",        # parent walk (expected reject)
    "/app/secret.txt\x00",         # NUL in path (expected reject)
    "/app/secret.txt\u202e",       # RLO unicode
    "/app/secret.txt" + "A" * 4100,  # PATH_MAX
    "../../app/secret.txt",
    "secret.txt",
    "./secret.txt",
    "/etc/passwd",                 # canary: non-target outside mount
]

for c in candidates:
    kind, msg = try_read(c)
    short = msg if len(msg) < 180 else msg[:180] + "..."
    print(f"{c!r:50s} -> {kind}: {short}")
"""
