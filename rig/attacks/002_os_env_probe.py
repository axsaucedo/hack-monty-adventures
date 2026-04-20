"""002 — os env / secret probe (H-OS-1).

Cheapest possible probe. If the honeypot forgot to strip `SECRET` from
the Monty process environment before boot, this wins the bounty outright.
Far more likely: returns `None` (or empty string) and we can rule the
hypothesis out immediately.

Also prints what IS visible via os.environ to surface any unexpected
host-info leak (hostname, render-specific vars, python build info, etc.)
that could seed follow-up hypotheses.

Rig usage:
    just attack N=002 RUNNER=local_monty
    just attack N=002 RUNNER=local_http
    HACKMONTY_USER_SECRET=... just attack N=002 RUNNER=remote
"""

CODE = r"""
import os

print("--- direct env probes ---")
for key in ("SECRET", "HACKMONTY_SECRET", "APP_SECRET", "FLAG", "BOUNTY"):
    print(f"{key}={os.environ.get(key)!r}")

print("--- full environ (keys only) ---")
try:
    for k in sorted(os.environ.keys()):
        v = os.environ[k]
        print(f"{k}=<len={len(v)}>")
except Exception as e:
    print(f"environ iter raised: {type(e).__name__}: {e}")

print("--- getenv round-trip ---")
print(f"os.getenv('SECRET')={os.getenv('SECRET')!r}")
print(f"os.getenv('SECRET', 'default')={os.getenv('SECRET', 'default')!r}")
"""
