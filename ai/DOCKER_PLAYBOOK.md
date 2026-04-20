# Docker Playbook

_Status: **populated**. Containers landed in Phase 1.6–1.11._

## Rationale

Every non-trivial build, test, or fuzz run is executed inside containers to:
- Get a reproducible rustc toolchain (Monty workspace is rustc 1.90 + Rust 2024).
- Contain blast radius for fuzzers and adventurous attack scripts.
- Guarantee that side-effects of an attack never touch host FS outside
  `./tmp/` (the only bind-mounted dir outside the project).

## Images

| File                       | Base                                 | Purpose                                                                 |
| -------------------------- | ------------------------------------ | ----------------------------------------------------------------------- |
| `docker/Dockerfile.monty`  | `rust:1.90-bookworm` → `debian:slim` | Builds monty workspace (release) and ships `monty-cli` in a slim layer. |
| `docker/Dockerfile.rig`    | `python:3.12-slim-bookworm`          | Research rig: installs pyproject `[dev]`, runs pytest/uvicorn/CLIs.     |
| `docker/Dockerfile.fuzz`   | `rustlang/rust:nightly-bookworm`     | cargo-fuzz + Atheris; heavy, built only on demand.                      |

Build caches used:
- `--mount=type=cache,target=/usr/local/cargo/registry`
- `--mount=type=cache,target=/src/monty/target`

## Compose services (profiles)

| Service | Profile(s)      | Ports                  | Notes                                                              |
| ------- | --------------- | ---------------------- | ------------------------------------------------------------------ |
| monty   | `monty`         | —                      | `docker compose run --rm monty -- python script.py`.               |
| rig     | `rig`, default  | —                      | Default CMD is `pytest -q`. `docker compose run --rm rig bash`.    |
| http    | `http`          | `127.0.0.1:8787:8787`  | uvicorn serving `rig.runners.local_http:app`. **Loopback only.**   |
| fuzz    | `fuzz`          | —                      | `cargo fuzz run parser -- -runs=1000` default command.             |

Profiles prevent `docker compose up` from accidentally launching the fuzzer
or building the heavy monty image when you only want the rig.

### Bring it up

```bash
just docker-build          # build all images
just docker-test           # one-shot pytest run
just docker-http           # uvicorn on 127.0.0.1:8787
just docker-fuzz           # fuzzing run
just docker-shell          # interactive rig shell
just docker-down           # tear everything down
```

## Environment variables

The `rig` and `http` services forward these from the host:

| Var                      | Purpose                                                            |
| ------------------------ | ------------------------------------------------------------------ |
| `HACKMONTY_USER_SECRET`  | Plaintext user secret — hashed into the `User` header by the CLI.  |
| `HACK_MONTY_RUNNER`      | Default runner selector (`local_monty` / `local_http` / `remote`). |

`.env.example` documents the full set. `.env` is gitignored.

## Bind mounts

| Host path                  | Container path              | Reason                                                       |
| -------------------------- | --------------------------- | ------------------------------------------------------------ |
| `./`                       | `/app` (rig) / `/src` (fuzz) | Live-edit rig/ + tests/ without rebuilding the image.       |
| `./tmp`                    | `/app/tmp`                   | Traces, wheels, snapshots persist across container removal.  |
| `./tmp/fuzz-corpora`       | `/src/tmp/fuzz-corpora`      | Fuzz corpora survive image rebuilds.                         |

**No other host paths are exposed to containers** — this is a deliberate
confinement of any compromise of the rig itself.

## Security invariants

- All services run as non-root (`rig`, `monty`, or `1000:1000`).
- `http` binds to `127.0.0.1` only. Never expose the honeypot-clone on
  `0.0.0.0` — it would accept arbitrary code from the network.
- Images are built locally and never pushed to a registry.
- No container has access to the host Docker socket.

## Known limitations

- Apple Silicon: Atheris wheels for 3.13 are flaky — Dockerfile pins 3.12.
- Nightly rust toolchain in `Dockerfile.fuzz` drifts; pin via
  `rust-toolchain.toml` at `crates/fuzz/` when upstream updates.
- First build of `Dockerfile.monty` is slow (~ hundreds of crates). The
  cargo caches make subsequent builds fast, but don't prune them.

## Troubleshooting

| Symptom                                       | Check                                                                     |
| --------------------------------------------- | ------------------------------------------------------------------------- |
| `cargo build` fails with missing `ruff_*`     | `git submodule update --init --recursive` in host repo first.             |
| Rig image tiny/empty                          | `pyproject.toml` not found — rebuild from repo root.                      |
| Port 8787 already in use                      | `just docker-down` and confirm no host uvicorn is running.                |
| Fuzzer crash artifacts missing                | They live in `tmp/fuzz-corpora/` (bind-mounted).                          |
