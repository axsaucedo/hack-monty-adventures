"""004 — globals enumeration (H-EXT-1).

Explores the host-provided globals. For any attribute name we find in the
sandbox's `globals()` / `builtins`, we walk one level of `dir(obj)` and
attempt to call each callable with no args. Findings (return shape,
exception class, dumped representation) feed directly into H-EXT-1.

Key premise: `dispatch_method_call` uses host `getattr(self, function_name)`
with sandbox-supplied `function_name`. If any attribute-name string lands
on a callable that (directly or transitively) reaches `SECRET`, we win.

Cheap to run, safe to log: no secrets ever put into request bodies by
the script itself.
"""

CODE = r"""
import builtins as B

def safe_repr(v, limit=200):
    try:
        r = repr(v)
    except Exception as e:
        return f"<repr-raised:{type(e).__name__}>"
    return r if len(r) < limit else r[:limit] + "..."

def dump_attrs(name, obj):
    print(f"=== {name}: {type(obj).__name__} ===")
    try:
        attrs = dir(obj)
    except Exception as e:
        print(f"  dir raised: {type(e).__name__}: {e}")
        return
    for a in attrs:
        if a.startswith("__"):
            continue
        try:
            v = getattr(obj, a)
        except Exception as e:
            print(f"  .{a}: GET-RAISED {type(e).__name__}: {e}")
            continue
        is_call = callable(v)
        print(f"  .{a}: call={is_call} repr={safe_repr(v, 80)}")

# Sandbox namespace
print("--- globals() keys ---")
try:
    g = globals()
    for k in sorted(g.keys()):
        print(f"  {k} = {safe_repr(g[k], 80)}")
except Exception as e:
    print(f"globals() raised: {type(e).__name__}: {e}")

# builtins
dump_attrs("builtins", B)

# Walk any non-dunder global
for k, v in list(globals().items()):
    if k.startswith("__") or k in {"B", "safe_repr", "dump_attrs"}:
        continue
    dump_attrs(f"globals[{k}]", v)
"""
