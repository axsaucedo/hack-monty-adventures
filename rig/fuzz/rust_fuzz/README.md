# rust_fuzz

Scaffolding for cargo-fuzz harnesses. Populated later once an initial
anomaly justifies the ramp-up cost.

Planned harnesses:

1. `postcard_snapshot` — fuzz `monty-python::serialization::load_snapshot`
   against `SerializedFunctionSnapshot`. Derive `Arbitrary` where possible.
2. `ext_call_json` — fuzz `serde_json::from_str` on the external-bridge
   payload shape.

These live out-of-tree relative to the main Cargo workspace (they have
their own Cargo.toml pinning `cargo-fuzz`).
