# 08 — Stdlib shims

_Source: `monty/crates/monty/src/modules/{os,sys,asyncio,datetime,math,pathlib,re,typing}.rs` + `json/`._

## Design pattern

Every shim module:
1. Creates a `Module` value at VM startup (`create_module`) with attrs
   pre-populated.
2. Attrs are either:
   - `Value::ModuleFunction(...)` — dispatched by `modules::call`, returns
     `CallResult::Value` or `CallResult::OsCall` / `CallResult::ExtCall`.
   - `Value::Property(Property::Os(OsFunction::…))` — property-style yields.
   - `Value::Builtin(Builtins::Type(…))` — shim class (e.g. `Path`).
3. Any operation that needs the host yields **through the external bridge**
   (`OsFunction`, `ExtFunction`). The interpreter never does I/O.

## Per-module audit

| Module     | LOC | Notable attributes                                                    | Host-reach ops                                                                                                  |
| ---------- | --- | --------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `os`       | 116 | `getenv`, `environ`                                                   | Both yield. Host decides what to return. `environ` is a **Property** (auto-invoked on access).                   |
| `sys`      | 60  | ?                                                                     | Need to inspect.                                                                                                |
| `pathlib`  | 33  | `Path` class                                                          | All I/O methods yield via `OsFunction::{Exists,IsFile,IsDir,IsSymlink,ReadText,ReadBytes,WriteText,WriteBytes,Mkdir,Unlink,Rmdir,…}`. |
| `asyncio`  | 144 | loop/task primitives                                                  | Cross-task state — worth a dedicated read (see `07_async_runtime.md`).                                           |
| `math`     | 1451| pure                                                                  | None (compute only). Large LOC = lots of numerical surface.                                                      |
| `re`       | 606 | `compile`, `match`, `search`, `sub`, `findall`, pattern cache         | Backed by `fancy-regex` (supports backrefs). See `AS-04` in ATTACK_SURFACE. Pure; no host reach.                 |
| `json`     | ~1692 | `loads`, `dumps` (+ string-cache); jiter underneath                 | Pure. Deserialization surface is enormous.                                                                      |
| `datetime` | 50  | `date`/`datetime`/`timedelta`/`timezone` types                        | Pure; tz data hardcoded or yielded? Check.                                                                      |
| `typing`   | 70  | `Any`, `Optional`, etc.                                               | Metadata only.                                                                                                  |

## Bounty-relevant findings

### `os.getenv` and `os.environ`

`crates/monty/src/modules/os.rs` shows `getenv` *unconditionally* returns
`CallResult::OsCall(OsFunction::Getenv, args)`. The host must implement the
lookup. The honeypot at hackmonty.com almost certainly either:
- returns `None` for any unknown key; **or**
- strips `SECRET` from the env before handing it to Monty; **or**
- does not handle `OsCall::Getenv` for this bounty at all (returns `None`).

**Attack angles**:
- Request `os.environ` (not `getenv`) — hoping the host hands back the full
  dict without the `SECRET` strip.
- Keys differing only by case, leading/trailing whitespace, NUL, or
  Unicode-normalization-confusable characters (if the host strips `SECRET`
  by exact-string match before dispatching to `os.environ`).
- Request many variants in one run to exercise all handler branches.

### `pathlib.Path`

`Path.read_text('/app/secret.txt')` will yield `OsFunction::ReadText`. The
host has two options:
1. Not mount `/app/` → `MountError::NoMountPoint` → never reaches host FS.
2. Mount `/app/` read-only → `resolve_path` canonicalizes and enforces
   `check_boundary`. Extremely tight (see `15_path_security.md`).

If the honeypot mounts nothing, `Path` methods likely error out with
`NoMountPoint` — then the attack must target `fs/path_security.rs` **as
data-reachable** (i.e., find a way to make the honeypot host call
`resolve_path` with an attacker-supplied base).

### `sys`

60 LOC — small enough that the entire surface should be mapped. Candidates:
- `sys.argv` — host-supplied. Does it leak the Monty invocation command?
- `sys.executable` — would reveal the Python host binary (partial bounty).
- `sys.modules` — if populated, could be walked for names.

### `re` via `fancy-regex`

Backreferences supported. Known historical bug classes:
- Engine state leaks between compiles (pattern cache confusion).
- Capture-group reuse across inputs.
- Unicode class edge cases that produce different match sets than CPython.

Not a path to secret-read *directly*, but could act as an **oracle** if
regex behavior depends on host-private state.

### `json`

Jiter under the hood. Jiter has had perf-focused releases — worth a CVE
sweep (Phase 4) for any prior integer overflow or state-leak advisories.
Not host-reaching but large parser surface for fuzzing.

## Attack log starters (feed into HYPOTHESES.md)

1. `os.environ[k]` probes with variant `k`: lowercase, trailing space, NUL,
   NBSP (U+00A0), full-width `ＳＥＣＲＥＴ` (if host filter is ASCII-only).
2. `os.getenv("SECRET\0")` — does the host preserve embedded NUL?
3. `os.environ` raw — does the host strip all secrets or only known keys?
4. `pathlib.Path("/app/secret.txt").read_text()` — baseline: expect
   `NoMountPoint` or `PermissionError`.
5. `pathlib.Path("/app/secret.txt").exists()` — boolean leak check.
6. `json.loads` of deeply nested / adversarial numeric inputs — trigger
   anomalies that correlate with host state.
7. `re.compile(pat).match(s)` with backref patterns — state-reuse oracle.
