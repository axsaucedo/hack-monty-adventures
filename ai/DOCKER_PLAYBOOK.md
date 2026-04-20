# Docker Playbook

_Status: stub. Finalized during Phase 1.6–1.11._

## Images
- `docker/Dockerfile.monty` — pinned rustc toolchain; builds Monty from the
  submodule SHA.
- `docker/Dockerfile.rig` — Python image with pyproject deps.
- `docker/Dockerfile.fuzz` — cargo-fuzz + Atheris + Hypothesis.

## Compose
`docker-compose.yml` brings up `local_http` + rig + fuzzer. Logs/artifacts
land in `tmp/` via a bind mount.

## Just targets
- `just docker-build`
- `just docker-test`
- `just docker-fuzz`
- `just docker-http`
- `just docker-shell`

## Notes
- Uses the user's existing local Docker daemon. No images pushed remotely.
- All containers write artifacts to `tmp/` (host bind mount) so they survive
  container removal.
