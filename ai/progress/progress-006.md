# progress-006

- timestamp: 2026-04-20T22:13:01Z
- commit: c3777097840a393e6a565138c128fe69aaf9be6a

## Recent commits

```
c377709 feat(rig+ai): fs/ audit, dep CVE profiles, fuzz harness stubs, hypothesis tests
65f580d feat(rig): trace_diff, triage, cve_replay, runner_equiv, checkpoint, refresh_instructions, hypothesis_miner, autopilot + tests
8c2f678 docs(ai): FUZZING_PLAN.md + 23 campaign cross-ref stubs
4fd7969 docs(ai): 10 Phase-2 subsystem deep dives
db33437 docs(ai): adjacent-interpreter CVE corpus (6 ecosystems)
6bcea9c docs(ai): PyO3/FFI deep dive (zero unsafe) + SBOM generation
664f0e9 docs(ai): expand THREAT_MODEL, ATTACK_SURFACE, TESTING_PLAN stubs
ad5a827 feat(rig): snapshot_forger.py + A-0005 framing probes + F-0006
c436146 docs(ai): add H-SNAP-3/H-SNAP-4 hypotheses + F-0004/F-0005 findings
c8e1b60 docs(ai): add 10b snapshot serde conversions deep dive
```

## Findings tail

```
Next steps: H-SNAP-3, H-SNAP-4.

## F-0005 · snapshot · `MontyObject::{Repr, Cycle}` are deserializable but documented output-only (code-review)

Discovered: 2026-04-20 · code review
Summary: `crates/monty/src/object.rs:227-333` — `MontyObject` has a
blanket `#[derive(serde::Serialize, serde::Deserialize)]`, yet
rustdoc for the `Repr(String)` and `Cycle(HeapId, String)` variants
explicitly states "This is output-only and cannot be used as an input
to `Executor::run()`." The `Executor::run()` path validates inputs, but
`load_snapshot` / `load_repl_snapshot` do not — the deserialized
`args`/`kwargs` are threaded straight into `PyFunctionSnapshot` (see
`monty_cls.rs:1104-1117`). The claimed invariant is not enforced on
the snapshot-resume wire.
Minimal repro: none yet — blocked on `p6-snapshot-forger`.
Next steps: H-SNAP-4 probe P-SNAP-1c.

---

## F-0006 — Snapshot integrity hash is SHA-256, not HMAC

**Status**: confirmed empirically (attack A-0005).  
**Source**: `monty/crates/monty-python/src/serialization.rs` (framing) + `rig/attacks/005_snapshot_framing.py`.

### Evidence

1. Empirical: `hashlib.sha256(blob[34:]).hexdigest() == blob[2:34].hex()` on a live snapshot dump.
2. Empirical: digest-flipped blob is rejected with `Serialized data integrity check failed` (so the check is real).
3. Empirical: identity-mutation + digest-recompute is accepted — no keyed verification.

### Upgrade path for the fix

A host-trust boundary would need either:
- An HMAC keyed with a secret only the trusted emitter has, or
- A signature (ed25519/etc.), or
- An explicit "untrusted input" gate that re-validates every heap reference, object-kind, and length prefix post-deserialize.

### Attacker leverage

Any attacker who holds a snapshot blob can replace the payload with an arbitrary postcard-encoded `FunctionSnapshot` (subject to the postcard schema the `Deserialize` impls accept) and the loader will accept it. This is the engine for H-SNAP-1/3/4.
```

## Hypotheses tail

```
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

```
