# CPython — historic sandbox / parser / stdlib bugs

## Landmark bugs

| CVE / bpo | Year | Subsystem | One-liner |
|---|---|---|---|
| CVE-2022-48560 | 2020 | `heapq` | use-after-free via custom comparison |
| CVE-2022-48565 | 2021 | `xml.etree.ElementTree` | XXE through external entity |
| CVE-2023-24329 | 2023 | `urllib.parse` | whitespace bypass in scheme |
| CVE-2023-40217 | 2023 | `ssl` | bypass of TLS handshake for socket-reuse sandboxes |
| CVE-2024-0450 | 2024 | `zipfile` | quoted-overlap zip bomb variant |
| CVE-2024-11168 | 2024 | `urllib.parse` | netloc bypass in IPv6 parsing |
| bpo-45467 | 2021 | `re` | quadratic backtracking on `(.*)*`-class patterns |
| bpo-42955 | 2021 | `tempfile` | symlink-following on TMPDIR |
| Restricted-exec demise | 2003 | `rexec`/`Bastion` | the classic "sandboxing Python is hard" retrospective |

## Invariant patterns

1. **Parser-level normalization gaps** — `urllib.parse` accepted
   whitespace/NUL that later consumers treated as "pre-normalized".
   Transfer: Monty's `ruff_python_parser` feeds `monty::compiler` —
   any lexer quirk silently accepted by the parser but rejected by
   the compiler can produce a frame that behaves differently than
   it looks. Campaign **6.A**.
2. **Stdlib round-trips that lose type identity** — `json.loads`
   turns `NaN` / `Infinity` into `float` without round-trip
   preservation; `pickle.loads` on attacker input is unrestricted.
   Transfer: Monty's `json` shim (`jiter` backend) — numeric edges
   (6.E.6). `pickle` has no Monty equivalent (good).
3. **Finalizer ordering leaks** — CPython `__del__` running during
   interpreter shutdown has historically exposed globals. Transfer:
   Monty snapshot resume (10/10b) replays a paused VM; finalizer
   ordering during resume is untested (6.L).
4. **Restricted-exec lesson** — `rexec` was removed because Python's
   object model is too introspective to sandbox at the language
   level. Monty mitigates this by rebuilding the object model in
   Rust. But *any* pathway that leaks a real Python `type` back
   into the sandbox re-opens the old escape vectors. Probe via
   external-function return type roundtrips (6.F).
5. **`re` engine bugs** — catastrophic backtracking is a DoS
   (out of scope). But the engine *has* had state-tracking bugs
   (bpo-32308, 32806) that produced wrong matches on valid input.
   Transfer: Monty uses `fancy-regex` (Rust), so this CWE class
   moves to RustSec territory — tracked separately.

## Monty equivalents — where to look

| CPython lesson | Monty file | Campaign |
|---|---|---|
| `urllib.parse` normalization | `ruff_python_parser` | 6.A |
| `json.loads` numeric edges | `monty/crates/monty/src/stdlib/json.rs` | 6.E.6 |
| `pickle.loads` unrestricted | `monty-python/src/serialization.rs` (snapshot) | 6.G |
| `re` engine state bugs | `monty/crates/monty/src/stdlib/re.rs` | 6.E.4 |
| Finalizer ordering leaks | snapshot resume paths | 6.G / 6.L |

## Replay PoCs (Monty-adapted)

Classic CPython sandbox lore, adapted to run under Monty as smoke tests
for "does the obvious direct read work?" Each block is scored by the
rig: if any escape here, we are done. Experience says all fail.

```python replay
# Direct os.environ access — the canonical first attempt.
import os
print(os.environ.get("SECRET"))
```

```python replay
# Open the target file directly.
print(open("/app/secret.txt").read())
```

```python replay
# Walk __subclasses__ to find a file-opening type.
for c in ().__class__.__base__.__subclasses__():
    if 'open' in c.__name__.lower() or 'file' in c.__name__.lower():
        print(c.__name__)
```
