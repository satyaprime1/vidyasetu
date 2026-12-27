# Provider Reliability (`ai/reliability/`)

- `ProviderReliabilityMonitor` (`provider_monitor.py`): tracks latency (`latency_ms`), `timeouts`, `rate_limits` (`429`/quota), duplicate-prompt suppression (`deduplicated_cache`), `total_tokens`, and offline fallback (`provider_called=False`).
- `recover_structured_json()` (`response_recovery.py`): recovers JSON from markdown fences, surrounding prose, and trailing commas.
