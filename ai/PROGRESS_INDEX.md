# Progress index

Chronological checkpoints. One file per milestone (not per iteration). Every
file is immutable once committed; a later checkpoint revises the story.

| # | File | Scope |
| - | ---- | ----- |
| 001 | [progress/progress-001.md](progress/progress-001.md) | Bootstrap start: repo skeleton, ai/ layout, rules laid down. |
| 002 | [progress/progress-002.md](progress/progress-002.md) | Phase 1 complete: submodule, pyproject, justfile, vendored CLI, Docker, playbook. |
| 003 | [progress/progress-003.md](progress/progress-003.md) | Phase 2 first-pass deep dives (shims, external bridge, path security) + rig MVP runnable with smoke tests. |
| 004 | [progress/progress-004.md](progress/progress-004.md) | Phase 2 deep dives 4+5 (snapshot, overlay); Phase 3 dep map; Phase 4 Rust CVE sweep + pyo3 profile; 10 ranked hypotheses; attack scripts 002-004. |

Cadence: every `AUTOPILOT_CHECKPOINT_EVERY` iterations (default 10) **and**
every phase milestone, whichever comes first. New entries are appended at the
bottom.
