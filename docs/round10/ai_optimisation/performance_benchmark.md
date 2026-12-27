# Performance Benchmark

Measured on Windows (Python 3.13.9, offline deterministic mode):

- **Pre-optimisation baseline (20 `orchestrate()` calls):** `17.13 ms` total (`0.856 ms/call`).
- **Post-optimisation repeat calls (20 `orchestrate()` calls with state & module caching):** `5.67 ms` total (`0.283 ms/call` — **~3.0x faster**).
- **Benchmark suite (`run_orchestrator_benchmark()`):** 4 synthetic scenarios completed in `6.894 ms` total; repeat state cache hit latency = `0.254 ms`; `gemini_calls = 0`.
