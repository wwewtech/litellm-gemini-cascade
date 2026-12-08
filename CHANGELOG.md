# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Opt-in Prometheus metrics via `generate_config.py --metrics`, with Bearer
  authentication for `/metrics` and bounded label cardinality.
- Grafana dashboard (`dashboards/litellm-gemini-cascade.json`) and metrics docs.
- Integration coverage for metrics authentication and cascade telemetry.

## [1.1.0] - 2026-12-05

### Added

- Integration tests against the real LiteLLM proxy and a deterministic fake upstream.
- `cascade_doctor.py` for config, environment, cache, and live-proxy checks.
- Proxy-overhead benchmark (`benchmarks/bench_proxy.py`) and measured results.
- MkDocs Material documentation site with GitHub Pages workflow.
- GHCR multi-arch release workflow with provenance, SBOM, and source checksums.
- Python 3.10/3.13 CI compatibility matrix and coverage gate.

### Changed

- Unit tests now run under pytest with branch coverage instead of unittest discovery.
- README and contributing guides document the doctor, benchmark, docs, and GHCR image.

### Fixed

- Integration test harness now terminates Windows process trees and releases log handles.

## [1.0.0] - 2026-12-04

### Added

- Single-key default cascade config with four Gemini tiers.
- Optional multi-key config generator (`generate_config.py`).
- Docker and Docker Compose setup for Windows, Linux, and macOS.
- Multi-key Docker override (`docker-compose.multi-key.yml`).
- Unit tests for config generation, checked-in defaults, README links, and
  code fences.
- GitHub Actions CI: tests, Ruff, dependency audit, LiteLLM config
  validation, Docker build, smoke test, and compose validation, workflow
  linting, PowerShell parsing, and secret scanning.
- Windows autostart uninstall script.
- Linux systemd unit example and deployment guide.
- Ruff and pip-audit checks with a shared `pyproject.toml` configuration.
- SVG branding, architecture diagram, and client examples.
- Community health files: contributing guide, security policy, code of conduct,
  issue templates, pull request template, changelog, and roadmap.

### Changed

- README rewritten around BYOK, the single-key default, and optional multi-key
  mode.
- `start-litellm.ps1` now prefers `config.generated.yaml` when present, loads
  quoted/`export`-style `.env` values, and checks required variables.
- `restart-litellm.ps1` only stops LiteLLM/Python listeners and accepts
  `-Config`.
- `.env.example` now ships with one active key and optional commented keys.
- `.gitignore` now excludes generated multi-key configs and common caches.
- Docker Compose mounts configs read-only, drops capabilities, and limits logs.
- Docker entrypoint honors `CONFIG_FILE`, `HOST`, and `PORT` and forwards extra
  arguments.

### Fixed

- `generate_config.py` now handles UTF-8 BOM, `export` prefixes, and quoted
  values, and rejects `GEMINI_API_KEY_0`.
- `restart-litellm.ps1` no longer kills unrelated processes on port 4000.

### Security

- Pinned the LiteLLM proxy dependency.
- Added secret scanning in CI.
- Hardened the Docker image with a non-root user, capability drop, and
  `no-new-privileges`.
- Documented the localhost-only security model and key-handling practices.
