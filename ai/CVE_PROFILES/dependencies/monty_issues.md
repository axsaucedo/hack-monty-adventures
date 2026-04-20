# pydantic/monty issue tracker sweep

## Methodology

Grep the monty submodule's closed PRs/issues for security-adjacent keywords:
"CVE", "advisory", "security", "sandbox", "escape", "unsafe", "soundness",
"panic", "OOB", "use-after-free", "uninit".

## Snapshot notes

- Monty is pre-release; no CVE IDs issued.
- The public bounty program at hackmonty.com is effectively the
  upstream security policy.
- No closed security-only PRs exist at snapshot SHA — commits interleave
  security-relevant hardening with feature work.

## Commits worth reading (source-of-ideas rather than CVE-replay)

- Any PR touching `crates/monty/src/heap*.rs` — invariants around
  initialization and bounds. These back H-SNAP-3 / H-HEAP-1.
- Any PR touching `crates/monty/src/fs/path_security.rs` — the
  documented sole security boundary. Changes here deserve scrutiny.
- Any PR touching `crates/monty-python/src/serialization.rs` — snapshot
  serde; this is the source of F-0004/5/6.

## Verdict

No CVE to profile. Treat commit history as a secondary research surface
for hypothesis mining (plan calls this out as `hypothesis_miner.py`).
