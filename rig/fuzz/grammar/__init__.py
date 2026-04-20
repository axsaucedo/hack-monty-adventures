"""Grammar-guided Python AST fuzzer — stub.

Planned:
- Use `ast` (CPython) to generate valid modules from a weighted grammar.
- Weights come from ai/ATTACK_TAXONOMY.md (f-strings heavy, exceptions
  heavy, async medium).
- Round-trip through `ast.unparse()` -> feed to local_monty AND CPython.
- Diff RunResult shapes; any divergence feeds hypothesis_miner.

This is a stub; real implementation lands under autopilot ownership
once campaign 6.A generates the first baseline corpus.
"""
