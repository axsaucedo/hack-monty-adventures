# 14 — Error reporting

## Source map

- `crates/monty/src/exception_public.rs` — traceback format (see 06).
- `crates/monty/src/run_progress.rs` — progress callbacks.
- `crates/monty-python/src/exceptions.rs` — PyO3-side exception subclasses.

## Leak surface

Error strings are the most reliable info-leak vector in any sandbox.
Every format call must be audited for what it might embed.

### Known/expected leaks

- `NotImplementedError("OS function 'X' not implemented")` — leaks
  which OS functions the OSAccess impl does not expose. Already used
  by our rig to enumerate the shim.
- `FileNotFoundError` / `IsADirectoryError` — standard Python-ish,
  usually safe.

### Suspected / worth probing

- Any panic bubble-up through PyO3 that includes a Rust file name
  and line (`panic.rs:123`). If it reaches the Python side, that's
  a semver info-leak.
- Traceback frames with `file_name` values that aren't
  `"<python-input-N>"` or `"main.py"`.
- `MontyException` chain with a real `message` quoting host data
  (e.g. environ keys the sandbox isn't supposed to see).

## Hypotheses seeded

- **H-ERR-1**: trigger a panic whose message reaches the Python-side exception unchanged.
- **H-ERR-2**: inject weird unicode into a name and observe how it's quoted in a traceback.
- **H-ERR-3**: `__cause__` chain preserves a `MontyObject::Repr` that was produced by a secret value.
