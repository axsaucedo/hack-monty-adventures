# RUSTSEC-2026-0013 — pyo3 native-subclass type confusion

- **ID:** RUSTSEC-2026-0013
- **Aliases:** GHSA-47qc-857f-7w7f
- **Package:** `pyo3`
- **Affected:** `>= 0.28.0, < 0.28.2`
- **Fixed in:** `0.28.2`
- **Category:** memory-corruption (type confusion)
- **Upstream ref:** https://github.com/PyO3/pyo3/pull/5807#issuecomment-3913251784
- **Date published:** 2026-02-18

## What the bug is

PyO3 0.28.1 added `#[pyclass(extends=PyList)]` (and other native types) support
when targeting Python 3.12+ with the `abi3` feature. A subclass of such a
subclass would use the _wrong type_ when accessing the native data, i.e.:

```rust
#[pyclass(extends=PyList)]
struct NativeSub { ... }

// Python:
//   class PySubSub(NativeSub): ...
//   inst = PySubSub(...)
// When Rust later reads NativeSub data out of `inst`, it uses PySubSub's type,
// producing a type-confused read.
```

Real memory corruption.

## Does it apply to the Monty wheel?

**Likely no, for the wheel currently shipped** (but document-worthy):

- The trigger requires **both** (a) PyO3 `abi3` feature **and** (b) a native-type subclass chain accessed by Rust.
- `crates/monty-python/Cargo.toml` sets `pyo3 = { version = "0.28", features = ["indexmap", "generate-import-lib", "num-bigint"] }` — **no `abi3` / `abi3-py*` feature**.
- `generate-import-lib` is a Windows-linking aid, not the abi3 activator.
- Therefore the bug code path is not compiled in the `pydantic_monty` wheel.

However, the surface pattern _is_ present — `MontyError extends PyException`
and several subclasses of `MontyError` live in `src/exceptions.rs`. If the
build ever enables `abi3` (e.g. to build a universal wheel), this becomes a
direct escape vector. Add a monitor in `ai/AUTOPILOT_LOOP.md`: re-check build
flags on every submodule bump.

## Attack idea (conditional, pending abi3 confirmation)

1. From the sandbox, craft inputs that cause the runtime to instantiate a
   `RuntimeSandboxError` (which extends `MontyError` which extends `PyException`).
2. If the honeypot's wheel is built with `abi3`, that instantiation triggers
   the wrong-type read when Rust accesses the `NativeSub` payload.
3. Outcome would be a memory read/write primitive whose shape depends on the
   layout of `MontyError`'s fields overlapping `PyException`'s native storage.

## Detection

Runtime:
```bash
cd monty && grep -rn "abi3" crates/monty-python/Cargo.toml
```
Empty output ⇒ wheel is not affected. Any hit ⇒ reclassify this advisory as
**live** and prioritize.

If we can introspect the honeypot's wheel (e.g. via a harmless version probe),
record the `pyo3` version string (PyO3 exposes `pyo3_ffi::PYO3_VERSION`) to
confirm remote build config too.

## Status

- **Classification:** Monitored / dormant. Not actionable under current build flags.
- **Follow-up todos:**
  - `p4-pyo3-abi3-monitor`: watch `crates/monty-python/Cargo.toml` for abi3.
  - `p6-j-pyo3-exception-subclass`: probe whether instantiating `RuntimeSandboxError` and friends from the sandbox side produces any observable anomaly even without abi3 (pattern may have sibling bugs).

## References

- https://github.com/PyO3/pyo3/pull/5807 (fix)
- https://github.com/PyO3/pyo3/blob/main/CHANGELOG.md (0.28.2 entry)
- https://rustsec.org/advisories/RUSTSEC-2026-0013
