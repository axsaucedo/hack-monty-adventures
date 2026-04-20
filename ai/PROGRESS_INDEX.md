# Progress index

Chronological checkpoints. One file per milestone (not per iteration). Every
file is immutable once committed; a later checkpoint revises the story.

| # | File | Scope |
| - | ---- | ----- |
| 001 | [progress/progress-001.md](progress/progress-001.md) | Bootstrap start: repo skeleton, ai/ layout, rules laid down. |
| 002 | [progress/progress-002.md](progress/progress-002.md) | Phase 1 complete: submodule, pyproject, justfile, vendored CLI, Docker, playbook. |
| 003 | [progress/progress-003.md](progress/progress-003.md) | Phase 2 first-pass deep dives (shims, external bridge, path security) + rig MVP runnable with smoke tests. |

Cadence: every `AUTOPILOT_CHECKPOINT_EVERY` iterations (default 10) **and**
every phase milestone, whichever comes first. New entries are appended at the
bottom.
