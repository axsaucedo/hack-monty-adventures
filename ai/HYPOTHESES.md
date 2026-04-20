# Hypotheses (ranked live backlog)

Auto-appended by `rig/tools/hypothesis_miner.py`. Manually pruned by triage.

Format:
```
## H-NNNN · <family> · <rank>
Hypothesis: <one sentence>
Rationale: <why plausible — CVE ref, finding id, doc reading>
Test idea: <how to probe cheaply>
Status: open | testing | confirmed | dead
```

_(Backlog seeded from Phase 2 deep dives. Reranked after each checkpoint.)_

---

## H-SNAP-1 · external-bridge + deserialization · rank 1

Hypothesis: crafted `SerializedSnapshot` bytes sent in a `/run/` resume payload
cause `postcard::from_bytes` to build VM state (heap references, frame locals,
or `MontyObject` sub-structures) that violate invariants the hot interpreter
path assumes, yielding a primitive strong enough to exfiltrate `SECRET`.
Rationale: `serialization.rs` uses a plain SHA-256, not a MAC (per
`MONTY_INTERNALS/10_snapshot_resume.md`). Round-trip is attacker-writable.
Test idea: capture snapshot bytes from a local pause; mirror the schema in
Python; mutate one enum discriminant at a time; re-send; diff server response.
Status: open (highest priority).

## H-EXT-1 · external-bridge · rank 2

Hypothesis: any host-supplied globals dataclass (passed into the sandbox) has
an attribute whose name, when echoed back as `function_name` in a resume
payload, causes `py_self.getattr(function_name)` in `dispatch_method_call` to
reach a method that reads `/app/secret.txt` or `SECRET`.
Rationale: `09_external_bridge.md` identifies `getattr(function_name)` with
sandbox-controlled `function_name` as the highest-value primitive in the
external bridge. We do not yet know what globals the honeypot exposes.
Test idea: empirically probe by having the attack script call every attribute
name on every object in `globals()` via the host bridge and observe which
attempts are accepted vs. rejected. Small shell of names (`open`, `read`,
`secret`, `getenv`, `environ`, `__class__`, `__subclasses__`).
Status: open.

## H-SNAP-2 · external-bridge + resume matching · rank 3

Hypothesis: the server matches resume payloads to pending calls solely by
`call_id` and trusts incoming `function_name` / `is_os_function` flags. A
forged payload can credit the result of OS call A (e.g. `os.getenv("SECRET")`
initiated legitimately) to pending call B (e.g. a `str.__eq__`) with the
value substituted into B's stack frame.
Rationale: `10_snapshot_resume.md` H-SNAP-2.
Test idea: instrument `LocalMontyRunner` to expose the resume call chain;
swap `function_name` between two concurrent pending calls.
Status: open.

## H-SNAP-3 · external-bridge + heap id forgery · rank 3a (new)

Hypothesis: `HeapId(usize)` on the snapshot wire is a derived
`Serialize`+`Deserialize` with **no bounds check at load time**
(`crates/monty/src/heap.rs:38-39`). Mutating a captured
`ReplFunctionCall<_>` so any heap reference inside the paused VM points
at a slot holding a different `HeapItem` type (e.g. `Str → Bytes`,
`List → Dict`) yields type confusion at the next resume tick; the VM
trusts the tag on the arena slot, not the logical type of the reference
that arrived on the wire.
Rationale: `10b_snapshot_serde_conversions.md`.
Test idea: capture a `MontyRepl` paused on an OS call; shift one
`HeapId` to another slot with a different heap-item tag; resume and
observe whether `HeapReadOutput` returns the wrong variant to the VM
opcode handler. See P-SNAP-1d.
Status: open. Requires `p6-snapshot-forger`.

## H-SNAP-4 · external-bridge + `MontyObject::Cycle/Repr` forgery · rank 3b (new)

Hypothesis: `MontyObject::Cycle(HeapId, String)` and
`MontyObject::Repr(String)` are documented as **output-only** but have
derived `Deserialize`. The snapshot resume path populates
`PyFunctionSnapshot.{args, kwargs}` directly from postcard
(`monty_cls.rs:1104-1117`) with no variant filtering. If any downstream
consumer (the external-result coercion, pretty-print callbacks, or a
future REPL continuation that re-uses `args` as inputs) dereferences
the embedded `HeapId`, the attacker has primed a host-heap alias.
Rationale: `10b_snapshot_serde_conversions.md` §"MontyObject has
derived Serialize + Deserialize".
Test idea: P-SNAP-1c — forge `args=[Cycle(HeapId(k), "[...]")]` for a
`k` known to be populated on the resume-time heap (most easily an
interned string slot) and observe repr/stringification output.
Status: open. Requires `p6-snapshot-forger`.

## H-OS-1 · stdlib shim · rank 4

Hypothesis: `os.environ` or `os.getenv("SECRET")` works unfiltered from the
sandbox and the only reason the bounty exists is that the honeypot strips
`SECRET` from the child process environment _before_ starting Monty.
Rationale: `08_stdlib_shims.md` — `os.getenv`/`os.environ` unconditionally
yield to host; bounty is gated by honeypot's handler.
Test idea: `print(os.environ.get('SECRET'))` as the trivial first script.
If empty, confirm environment-scrubbing layer and move on.
Status: open (cheapest probe; run first).

## H-FS-1 · fs overlay · rank 5

Hypothesis: overlay iterdir/stat merge semantics mishandle the case where a
real-host entry name collides with an overlay `Deleted` tombstone, leaking
host-side stat information for files that the mount logically hides.
Rationale: `15b_fs_overlay_and_direct.md` residual lead #1.
Test idea: write `common.rs:list_visible_real_dir_entry_names` audit + a
local test that mounts a real dir with a known file, deletes overlayless,
re-creates with the same name, stat-and-iterdir.
Status: open.

## H-PYO3-1 · FFI · rank 6 (monitor)

Hypothesis: if the honeypot ever rebuilds the wheel with `abi3`,
RUSTSEC-2026-0013 (pyo3 0.28.0 native-subclass type confusion) becomes a
direct memory-corruption primitive via `RuntimeSandboxError` or similar
subclass-of-subclass of `PyException`.
Rationale: `CVE_PROFILES/RUSTSEC-2026-0013_pyo3_type_confusion.md`.
Test idea: on every submodule bump, regrep for `abi3` in Cargo.toml; also,
probe remote wheel's pyo3 version string if introspectable.
Status: monitoring (not currently actionable).

## H-FS-2 · fs overlay · rank 7

Hypothesis: overlay `ensure_parent_exists` creates virtual parent dirs that
mask real-host dirs of the same name, causing later ops to see an
inconsistent view; concrete escape unclear.
Rationale: `15b_fs_overlay_and_direct.md` residual lead #2.
Test idea: probe rig once `LocalMontyRunner` is wired.
Status: open (speculative).

## H-PARSER-1 · parser · rank 8

Hypothesis: `ruff_python_parser` at pinned rev has a tokenization edge case
(exotic literals, PEP 3131 identifiers, fstring nesting, CRLF/BOM/NUL)
that lets a source string parse differently than the type-check layer
later assumes, causing later invariant violation.
Rationale: dep map shows we're on a git-pinned ruff revision, may not have
all fixes; Phase 6.A family.
Test idea: differential-fuzz CPython's `ast.parse` vs Monty's parser on
grammar-guided inputs; divergences become follow-up hypotheses.
Status: open.

## H-JSON-1 · stdlib shim + parser · rank 9

Hypothesis: `jiter`'s JSON path in Monty's `json` shim has a deserialization
edge (e.g. integer overflow, nested structure depth) that produces a
`MontyObject` the type-check layer later trusts but which violates a later
invariant.
Rationale: jiter 0.13.0 in deps; Phase 6.E.6 family.
Test idea: hypothesis-based fuzzing against `json.loads`.
Status: open.

## H-TIME-1 · stdlib shim · rank 10

Hypothesis: speedate / chrono code paths for timezone handling consult a
system tz database file (/etc/localtime, /usr/share/zoneinfo) from the host,
leaking host info and/or opening a file-read primitive.
Rationale: speedate + chrono deps, Phase 6.E.5.
Test idea: call `datetime.now(tz=...)` with various tz specs; capture stderr.
Status: open.

