# 01 — Parser / lexer

## Source map

- `crates/monty/src/parse.rs` (1783 lines) — AST → Monty's `Expr`/`PreparedNode`.
- `ruff_python_parser` (git pin `6ded4bed`) — the actual tokenizer+parser.
- `ruff_python_ast` — AST node types; Monty never sees raw tokens.

## What Monty does itself vs inherits from Ruff

Monty does **not** re-lex or re-parse. It calls `parse_module(src)` from
`ruff_python_parser` and walks the returned AST to build its own IR. So
every parser-level CVE in Ruff transfers directly here.

Monty's parse wrapper handles:

- Numeric literal normalization (`BigInt::from_str_radix`, `INT_MAX_STR_DIGITS` check).
- Nesting-depth limit: `MAX_NESTING_DEPTH = 200` in release, `30` in debug.
  Guard lives in the Monty walker, not in Ruff. This prevents the
  classic `((((x,),),),)` stack-overflow CPython ships today.
- F-string structural flattening to `FStringPart`/`FormatSpec`.
- `INT_MAX_STR_DIGITS` mirrored to match CPython's 4300 default.

## Attack surface

| Target | Where | Notes |
|---|---|---|
| AST panic on malformed source | Ruff panic tables | Ruff is hardened; cargo-fuzz targets exist upstream. |
| Nesting-depth bypass | `parse.rs` MAX_NESTING_DEPTH | Release vs debug differ (200 vs 30). |
| INT_MAX_STR_DIGITS bypass | `types::long_int` | Known CPython CVE-2020-10735 pattern. |
| f-string nesting depth | `fstring.rs` | f-strings-in-f-strings edges. |
| Serde roundtrip via `ParsedParam` | `serde::Serialize/Deserialize` derives | Parsed params cross the snapshot boundary — check `Option<ExprLoc>` deserialize for `None` vs garbage. |

## Hypotheses seeded

- **H-PARSE-1** (new): MAX_NESTING_DEPTH differs between debug/release
  builds — any assertion tested in debug may not trigger in release. Not
  an escape, just a consistency gap.
- **H-PARSE-2** (new): `ParsedSignature` derives `Deserialize` — a forged
  snapshot can inject an arbitrary signature. Downstream code in
  `compiler.rs` must assume these names are hostile.

## Probes (6.A campaign)

- A-006 — PEP 3131 confusables in identifiers.
- A-007 — BOM + NUL + CRLF combinations.
- A-008 — deeply nested f-string (`f"{f"{f"...{x}"}"}"` depth 31 in debug).
- A-009 — `1_0_0_0j` imaginary edge; bigint parse.
- A-010 — serde-roundtripped `ParsedSignature` with colliding names.

## Out of scope

Ruff panic bugs without a route-to-monty-panic are filed upstream, not
here.
