# 11 — Resource limits

## Source map

- `crates/monty/src/resource.rs` (603 lines) — `ResourceTracker`, `ResourceError`.

## Invariants

- `LARGE_RESULT_THRESHOLD = 100_000` bytes — pre-check bound for operations with predictable output size (sequence repeat, padding, pow, mul, shift).
- `check_pow_size` includes a 4× safety multiplier for `BigInt::pow` intermediate allocations (not tracked by the resource tracker).
- Every expensive stdlib operation calls `check_*` before allocating.

## Attack surface (not DoS — DoS is out of scope)

- **Boundary-crossing half-init**: if a `check_*` fails mid-operation
  (e.g. after partial allocation), the object left behind must be
  well-formed or unreachable. Verify by reading every caller of
  `check_*` and confirming no `expect`/`.unwrap()` follows a partial alloc.
- **Saturating arithmetic invariants**: `item_len.saturating_mul(count)`
  → always bounded. Good. But intermediate `BigInt::pow` uses the 4×
  estimate — if the real peak exceeds that, process-level OOM is the
  observable (still not an escape, but a signal of bad estimation).

## Hypotheses seeded

- **H-RES-1**: `check_pow_size` returns OK but `BigInt::pow` actually allocates >4× estimate → OOM signal.
- **H-RES-2**: An alloc refused mid-construction leaves a `HeapId` pointing at an uninitialized slot (interacts with H-HEAP-1).
