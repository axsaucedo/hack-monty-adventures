"""Snapshot forger — primitives behind H-SNAP-1/3/4 probes.

Wire format (verified empirically on pydantic-monty 0.0.16):

    [u16 version (LE)][32-byte SHA-256 of payload][postcard payload]

The SHA-256 is an *integrity hash*, not an HMAC — the attacker controls
every byte of the payload and can recompute the digest. Confirmed via
``hashlib.sha256(blob[34:]).hexdigest() == blob[2:34].hex()`` on real dumps.

Postcard-level field surgery lives in individual attack probes (they know
which field they're targeting). Here we only do byte-level ops so every
probe starts from the same primitives.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from typing import Callable

__all__ = [
    "SnapshotBlob",
    "capture_ext_call_snapshot",
    "mutate_payload",
    "break_digest",
    "bump_version",
    "truncate",
]


@dataclass(slots=True, frozen=True)
class SnapshotBlob:
    """Decomposed snapshot blob — byte-level view of the on-wire framing."""

    version: int
    digest: bytes
    payload: bytes

    @classmethod
    def from_bytes(cls, blob: bytes) -> "SnapshotBlob":
        if len(blob) < 34:
            raise ValueError(f"blob too short ({len(blob)} < 34)")
        return cls(
            version=int.from_bytes(blob[0:2], "little"),
            digest=blob[2:34],
            payload=blob[34:],
        )

    def rebuild(self, *, recompute_digest: bool = True) -> bytes:
        digest = (
            hashlib.sha256(self.payload).digest() if recompute_digest else self.digest
        )
        if len(digest) != 32:
            raise ValueError(f"digest must be 32 bytes, got {len(digest)}")
        return self.version.to_bytes(2, "little") + digest + self.payload

    def with_payload(self, new_payload: bytes) -> "SnapshotBlob":
        return replace(self, payload=new_payload)

    def with_digest(self, new_digest: bytes) -> "SnapshotBlob":
        return replace(self, digest=new_digest)

    def with_version(self, new_version: int) -> "SnapshotBlob":
        return replace(self, version=new_version)


def capture_ext_call_snapshot(code: str = "x = ext_call(1, 2)\nx") -> bytes:
    """Drive a fresh MontyRepl to its first external-call yield point and
    return the raw snapshot bytes. This is the seed for every mutation probe.
    """
    import pydantic_monty as pm  # lazy

    repl = pm.MontyRepl()
    snap = repl.feed_start(code)
    if type(snap).__name__ != "FunctionSnapshot":
        raise RuntimeError(f"expected FunctionSnapshot, got {type(snap).__name__}")
    return snap.dump()


def mutate_payload(blob: bytes, mutator: Callable[[bytes], bytes]) -> bytes:
    """Apply *mutator* to the postcard payload, then re-emit with a fresh
    digest so the resulting blob still passes any hash check.
    """
    b = SnapshotBlob.from_bytes(blob)
    return b.with_payload(mutator(b.payload)).rebuild(recompute_digest=True)


def break_digest(blob: bytes) -> bytes:
    """Flip every digest byte — probes whether the loader verifies the hash."""
    b = SnapshotBlob.from_bytes(blob)
    bad = bytes(x ^ 0xFF for x in b.digest)
    return b.with_digest(bad).rebuild(recompute_digest=False)


def bump_version(blob: bytes, new_version: int) -> bytes:
    b = SnapshotBlob.from_bytes(blob)
    return b.with_version(new_version).rebuild(recompute_digest=True)


def truncate(blob: bytes, keep: int) -> bytes:
    """Keep only the first *keep* bytes of the payload; rebuild framing."""
    b = SnapshotBlob.from_bytes(blob)
    return b.with_payload(b.payload[:keep]).rebuild(recompute_digest=True)
