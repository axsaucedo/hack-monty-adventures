# Dependency Map

_Phase 3 — first pass. Monty submodule SHA `4a942bb6ad9d4fe84a48a59fb87d671aea74e04f`._

Raw artifacts in `tmp/`:
- `cargo_tree_monty.txt` / `cargo_tree_monty_full.txt` — tree of `monty` crate.
- `cargo_tree_pymonty.txt` / `cargo_tree_pymonty_full.txt` — tree of `pydantic-monty`.
- `cargo_audit.txt` — advisory scan of `Cargo.lock` (419 crate deps).

Reproduce locally:
```bash
cd monty
CARGO_NET_GIT_FETCH_WITH_CLI=true cargo tree -p monty > ../tmp/cargo_tree_monty_full.txt
CARGO_NET_GIT_FETCH_WITH_CLI=true cargo tree -p pydantic-monty > ../tmp/cargo_tree_pymonty_full.txt
CARGO_NET_GIT_FETCH_WITH_CLI=true cargo audit > ../tmp/cargo_audit.txt
```

## Workspace members

| Crate | Path | Purpose |
|---|---|---|
| `monty` | `crates/monty` | Interpreter core + runtime + stdlib shims + sandbox FS layer |
| `pydantic-monty` | `crates/monty-python` | **PyO3 wheel** — external Python bindings (this is what the honeypot imports) |
| `monty-cli` | `crates/monty-cli` | CLI frontend |
| `monty_type_checking` | `crates/monty-type-checking` | `ty`-based static analysis |
| `monty_typeshed` | `crates/monty-typeshed` | Bundled stub files |
| `monty-bench` | `crates/monty-bench` | Benchmarks (pprof) |
| `monty-datatest` | `crates/monty-datatest` | Data-driven test harness |
| `monty-fuzz` | `crates/fuzz` | cargo-fuzz harnesses |
| `monty-js` | `crates/monty-js` | JS/WASM bridge |

## Direct deps — `monty` crate (the runtime we attack)

Pinned at the submodule's `Cargo.lock`:

| Crate | Version | Relevance to attack surface |
|---|---|---|
| `ruff_python_ast` | git `6ded4bed…` | AST types used by parser |
| `ruff_python_parser` | git `6ded4bed…` | **Parser** — 6.A family |
| `ruff_python_stdlib` | git `6ded4bed…` | Stdlib-name metadata |
| `ruff_text_size` | git `6ded4bed…` | Source spans |
| `jiter` | 0.13.0 | **JSON parser** — 6.E.6 family |
| `serde_json` | 1.0.149 | Secondary JSON path |
| `postcard` | 1.1.3 | **Snapshot format** — 6.G family (bincode-like, non-self-describing) |
| `fancy-regex` | 0.17.0 | **`re` shim backend** — 6.E.4 family |
| `num-bigint` | 0.4.6 | Big-int numerics — 6.N |
| `num-integer` / `num-traits` / `libm` | — | Numerics support |
| `chrono` / `speedate` | 0.4.44 / 0.17.0 | **`datetime` shim** — 6.E.5 |
| `indexmap` | 2.13.0 | Ordered dict backing |
| `hashbrown` | 0.16.1 | HashMap backing (host, not sandbox) |
| `ahash` | 0.8.12 | Hashing |
| `bytemuck` | 1.25.0 | Zero-copy casts — review for UB hypothesis tests |
| `itertools` | 0.14.0 | — |
| `smallvec` | 1.15.1 | — |
| `serde` | 1.0.228 | Ser/de framework |
| `strum` | 0.27.2 | Enum derives |
| `tempfile` | 3.24.0 (dev) | Test fixtures |

Full transitive tree (237 lines): `tmp/cargo_tree_monty_full.txt`.

## Direct deps — `pydantic-monty` crate (the FFI boundary)

| Crate | Version | Relevance |
|---|---|---|
| `pyo3` | **0.28.0** | **FFI boundary. See `CVE_PROFILES/RUSTSEC-2026-0013.md`** |
| `pyo3-async-runtimes` | 0.28.0 | async bridge to Python asyncio |
| `pyo3-build-config` | 0.28.0 (build) | Links against host Python |
| `send_wrapper` | 0.6.0 | Forces `Send` on non-`Send` types — review for thread-safety hypothesis |
| `tokio` | 1.50.0 | Async runtime |
| `sha2` | 0.10.9 | Hashing (User header derivation surface-adjacent) |
| `serde` / `serde_json` / `postcard` / `indexmap` / `num-bigint` | see above | Re-exports |

Full transitive tree (627 lines): `tmp/cargo_tree_pymonty_full.txt`.

## PyO3 feature flags (monty-python/Cargo.toml)

```toml
pyo3 = { version = "0.28", features = ["indexmap", "generate-import-lib", "num-bigint"] }
```

- **`abi3` is NOT enabled.** RUSTSEC-2026-0013 (pyo3 0.28.0 type confusion) requires `abi3` + Python 3.12+, so the headline advisory does **not** directly apply to the wheel shipped by the honeypot. Noted anyway in case the honeypot rebuilds with different flags.
- `generate-import-lib` affects Windows linking; not security-relevant here.
- `indexmap` + `num-bigint` just add `FromPyObject`/`IntoPyObject` impls.

## `#[pyclass(extends=...)]` surfaces

All native-subclass chains that the PyO3 advisory's bug class would otherwise apply to:

- `crates/monty-python/src/exceptions.rs:32` — `MontyError` extends `PyException` (native type).
- Then `RuntimeSandboxError`, `SnapshotError`, etc. subclass `MontyError`.

Under `abi3` on Python 3.12+, accessing `NativeSub` data from a sub-subclass would read the wrong type. The current build avoids abi3, but the _pattern_ (user code subclassing a PyO3 exception, instantiating it, catching/introspecting in Rust) is worth probing as a hypothesis.

## External git revisions (reproducibility pins)

| Dep | Git URL | Rev |
|---|---|---|
| ruff_python_* | https://github.com/astral-sh/ruff.git | `6ded4bed1651e30b34dd04cdaa50c763036abb0d` |
| ty_* | https://github.com/astral-sh/ruff.git | (same rev — `ty` lives in the ruff monorepo here) |
| salsa | — | `53421c2f…` (per `Cargo.lock`) |

## Python side (server stack — inferred, not bundled)

The honeypot server on hackmonty.com imports `pydantic_monty` (the wheel above) and wraps it with Starlette/Uvicorn behind Render. We do not have the honeypot source; our `LocalHttpRunner` implements the same schema. Our own rig Python deps (pyproject.toml):

- `pydantic` / `pydantic-core` — request validation.
- `starlette`, `uvicorn[standard]`, `fastapi`, `anyio`, `h11`, `httptools` — local-http wrapper.
- `httpx`, `ulid-py` — remote client.
- `pytest`, `pytest-asyncio`, `hypothesis` — test rig.

`pip-audit` / `osv-scanner` to be run in a follow-up commit and recorded in `CVE_RESEARCH.md`.

## SBOM

`cyclonedx-bom` → `tmp/sbom.json` — not yet generated. Track as todo.

## Gaps / next actions

1. Run `pip-audit` and `osv-scanner` against `pyproject.toml` — log in `CVE_RESEARCH.md`.
2. Generate CycloneDX SBOM for both Rust (`cargo-cyclonedx`) and Python (`cyclonedx-bom`).
3. Re-run `cargo audit` on every submodule bump; auto-refresh `CVE_RESEARCH.md`.
4. Investigate `send_wrapper` usages in `monty-python/src/` — document in `MONTY_INTERNALS/13_pyo3_ffi.md` (pending).
5. Investigate `bytemuck` casts in `monty` — look for any `cast_slice`/`cast` on user-controlled bytes.

## SBOM (P3.3) — generated

- Python environment: `tmp/sbom/python.cdx.json` (CycloneDX, `cyclonedx-py environment`).
- Rust workspace: `tmp/sbom/rust/*.cdx.json` — one per workspace member (`cargo cyclonedx`). Key files:
  - `pydantic-monty.cdx.json` — the FFI wheel (ships in the honeypot).
  - `monty.cdx.json` — the interpreter core.

Regenerate:
```bash
cyclonedx-py environment -o tmp/sbom/python.cdx.json
cd monty && CARGO_NET_GIT_FETCH_WITH_CLI=true cargo cyclonedx -f json
mv crates/*/*.cdx.json ../tmp/sbom/rust/
```

## Python dependency tree (pipdeptree)

Full capture: `tmp/pipdeptree.txt` (80 lines, regenerated on every
autopilot checkpoint). Direct deps of `hack-monty-rig` package:

- fastapi 0.136.0
- httpx 0.28.1
- pydantic-monty 0.0.16
- pydantic 2.13.3 (via fastapi)
- starlette 1.0.0 (via fastapi)
- uvicorn 0.44.0
- anyio 4.13.0
- h11 0.16.0 (via httpx/uvicorn)
- httptools 0.7.1 (via uvicorn[standard])
- logfire (observed installed, not a hard dep yet)
- pytest 8.x family
- atheris (optional, fuzz only)

## Version pinning

All direct deps pinned in `pyproject.toml`. Transitive versions captured
in `pipdeptree.txt` snapshot under tmp/ — regeneration is deterministic
because `uv lock`/`pip-tools`-style locking is implicit from uv's
virtualenv. `pip freeze > tmp/requirements.lock.txt` at every
checkpoint gives reproducibility.

Rust side: monty submodule pins all crates via its own Cargo.lock.
Submodule SHA is pinned in `.gitmodules`, documented in
`MONTY_ARCHITECTURE.md`.

## Advisory status (snapshot)

See `ai/CVE_PROFILES/dependencies/` — one file per package. Summary:
**zero open advisories** across the pinned surface as of snapshot date.
