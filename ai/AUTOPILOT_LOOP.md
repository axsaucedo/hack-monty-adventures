# Autopilot Loop

Implemented by `rig/tools/autopilot.py`. Runs until a confirmed successful
escape is documented OR the hypothesis backlog + CVE queue + fuzz budget are
all exhausted.

## Algorithm
```
iteration = load_iteration_counter()
while not success and backlog_or_fuzz_remaining():
    iteration += 1

    # 1. RELOAD working memory
    instr = read(".github/copilot-instructions.md")
    hyps  = top_n(read("ai/HYPOTHESES.md"), 50)
    finds = tail_n(read("ai/FINDINGS.md"), 20)
    dead  = tail_n(read("ai/DEAD_ENDS.md"), 20)

    # 2. PICK next action (weighted scheduler)
    action = scheduler.next(
        weights = {
          "hypothesis_test":   0.45,
          "cve_replay":        0.20,
          "fuzz":              0.15,
          "unexplored_family": 0.15,
          "remote_validate":   0.05,  # only if local success + secret present
        },
    )

    # 3. EXECUTE via Docker runners where applicable
    result = action.run(runners=[local_monty, local_http])
    maybe_remote = action.maybe_remote_validate(result)

    # 4. RECORD
    append("ai/ATTACK_LOG.md", result.log_entry())
    if result.anomaly:
        append("ai/FINDINGS.md", result.finding_entry())
        hypothesis_miner.spawn_followups(result) -> "ai/HYPOTHESES.md"
    elif result.clearly_inert:
        append("ai/DEAD_ENDS.md", result.dead_end_entry())

    # 5. SELF-EXPAND BACKLOG (autopilot grows its own work)
    scheduler.expand(newly_indexed_cves())
    scheduler.expand(adjacent_interpreter_new_issues())
    scheduler.expand(fuzz_divergences_this_cycle())
    scheduler.expand(new_monty_releases())

    # 6. CHECKPOINT
    if iteration % CHECKPOINT_EVERY == 0 or is_milestone(result):
        checkpoint.write_next()            # ai/progress/progress-{n}.md
        refresh_instructions.run()         # rewrite .github/copilot-instructions.md
        git_commit(conventional=True)

    # 7. NEVER PROMPT THE USER
    # On error: diagnose, retry with alternative, document in DEAD_ENDS, move on.
    # Skip remote entirely if HACKMONTY_USER_SECRET is unset.
```

## Stop conditions
- `FINDINGS.md` contains a `full-escape` entry AND `ai/DISCLOSURE_TEMPLATE.md`
  is populated with a remotely-validated repro.
- OR: `HYPOTHESES.md` open-count == 0, CVE replay queue empty, fuzz budget
  exhausted, no new topics generated for 3 consecutive cycles.

## Self-expansion sources
- Newly indexed CVEs (poll GHSA / OSV / NVD by package on a cadence).
- New issues/PRs on pydantic/monty and adjacent interpreters.
- Fuzz divergences → new grammars + new hypotheses.
- New Monty releases → bump submodule, re-run regression corpus.
- Findings produce both targeted follow-ups and generalizations.
