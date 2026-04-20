# Checkpoint 001 — Bootstrap begins

## Summary
Repo scaffolding underway. `.gitignore` + `tmp/` committed. `ai/` skeleton
being created in this same commit series.

## Done
- Approved comprehensive 13-phase plan (`~/.copilot/session-state/<id>/plan.md`).
- SQL backlog seeded with 119 todos and dependency graph.
- `.gitignore` + `tmp/.gitkeep` committed.
- `ai/RULES_OF_ENGAGEMENT.md` written.
- `ai/` directory layout created (skeleton files being filled).

## What we learned
- Project is legal-bounty-research scoped; hard constraint is "no vuln-introducing
  PRs anywhere in dep tree" and "no DoS".
- All remote traffic to `hackmonty.com` is Logfire-public.

## Next
- Finish filling `ai/` skeleton stubs.
- Create `.github/copilot-instructions.md` (the master status file).
- Add monty as a git submodule at a pinned SHA.
- Start Phase 2 deep-dive docs as we read monty's source.

## Open questions
- Rust toolchain for building Monty from source (will capture once submodule is
  in and Cargo.toml / rust-toolchain.toml are visible).
