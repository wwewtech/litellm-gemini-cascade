# Roadmap

## Done

- [x] Four-tier cascade with cache, quota guard, retries, and cooldowns
- [x] Single-key default plus optional multi-key generator
- [x] Docker Compose setup with a multi-key override
- [x] Unit tests, Docker build validation, workflow lint, and secret scanning
- [x] Real-proxy integration tests with a deterministic fake upstream
- [x] Config doctor, proxy benchmark, docs site, and GHCR release images
- [x] Examples, Linux systemd unit, and community health files
- [x] Opt-in Prometheus metrics and a Grafana dashboard

## Next

- [ ] Per-client virtual keys and budgets
- [ ] Request tracing
- [ ] Native Linux/macOS start/stop scripts
- [ ] Model auto-discovery from the Gemini API
- [ ] Optional Redis-backed cache and rate limits for multi-instance setups

## Ideas

- [ ] Config profiles for different free-tier quota layouts
- [ ] Benchmark comparisons across Gemini regions and prompt sizes
