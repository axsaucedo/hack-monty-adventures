# Hack Monty — justfile
# All targets are idempotent; prefer Docker for heavy work.

set dotenv-load := true
set shell := ["bash", "-euo", "pipefail", "-c"]

default:
    @just --list

# ---------- Env / install ----------

install:
    uv sync --all-groups || pip install -e ".[dev]"

fmt:
    ruff format rig tests

lint:
    ruff check rig tests

typecheck:
    mypy rig

audit:
    pip-audit -s osv
    # rust side (requires cargo + cargo-audit):
    -cd monty && cargo audit || true

# ---------- Tests ----------

test:
    pytest

test-fast:
    pytest -x --no-header -q

# Smoke / equivalence / regression suites
test-smoke:
    pytest tests/test_rig_smoke.py

test-equiv:
    pytest tests/test_runners_equivalence.py

test-regression:
    pytest tests/test_corpus_regression.py

# ---------- Runners ----------

# Run a numbered attack (e.g. `just attack N=001 RUNNER=local_monty`)
attack N RUNNER='local_monty':
    python -m rig.tools.run_attack --id {{N}} --runner {{RUNNER}}

replay TRACE:
    python -m rig.tools.trace_replay --trace {{TRACE}}

runner-equiv:
    python -m rig.tools.runner_equiv

triage:
    python -m rig.tools.triage

cve-replay:
    python -m rig.tools.cve_replay

# ---------- Autopilot ----------

autopilot:
    python -m rig.tools.autopilot

refresh-instructions:
    python -m rig.tools.refresh_instructions

checkpoint:
    python -m rig.tools.checkpoint

# ---------- Docker ----------

docker-build:
    docker compose build

docker-test:
    docker compose run --rm rig pytest

docker-fuzz:
    docker compose run --rm fuzz

docker-http:
    docker compose up -d http

docker-shell:
    docker compose run --rm rig bash

docker-down:
    docker compose down

# ---------- Fuzz (host) ----------

fuzz TARGET='parser':
    cd monty/crates/fuzz && cargo +nightly fuzz run {{TARGET}} -- -runs=1000
