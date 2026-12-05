# Contributing

Thanks for helping improve LiteLLM Gemini Cascade. This project is a small,
local-first tool, so focused changes and clear reproductions are especially
useful.

By participating, you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to contribute

- Report reproducible bugs with redacted logs.
- Suggest features or client integrations.
- Improve documentation, examples, or troubleshooting.
- Add tests for config generation and routing behavior.
- Share a deployment recipe (Docker, systemd, reverse proxy) in
  [Discussions](https://github.com/wwewtech/litellm-gemini-cascade/discussions).

## Development setup

Windows (native):

```powershell
git clone https://github.com/wwewtech/litellm-gemini-cascade.git
cd litellm-gemini-cascade
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Docker:

```bash
cp .env.example .env
docker compose config
docker compose up -d --build
```

## Tests

```powershell
.\.venv\Scripts\python -m ruff check .
.\.venv\Scripts\python -m pytest tests -m "not integration" --cov=generate_config --cov=cascade_doctor
.\.venv\Scripts\python -m pytest tests/integration -v -m integration
.\.venv\Scripts\python cascade_doctor.py --offline
.\.venv\Scripts\litellm --config config.yaml --validate_config
.\.venv\Scripts\python generate_config.py --keys 6 --output config.generated.test.yaml
.\.venv\Scripts\litellm --config config.generated.test.yaml --validate_config
.\.venv\Scripts\python -m pip_audit -r requirements.txt
```

Integration tests start the deterministic `demo/fake_gemini.py` upstream and a
real LiteLLM proxy on free local ports; they do not need a Gemini key.

Docs:

```powershell
.\.venv\Scripts\pip install -r requirements-docs.txt
.\.venv\Scripts\python -m mkdocs serve
.\.venv\Scripts\python -m mkdocs build --strict
```

Delete `config.generated.test.yaml` afterwards.

Docker changes should also pass:

```bash
docker build -t litellm-gemini-cascade:test .
docker compose config
```

## Config changes

- Keep `config.yaml` as the single-key default.
- If you change tiers, models, or quotas, update `generate_config.py` and the
  tests in `tests/test_generate_config.py` in the same change.
- Keep every deployment in a tier on the same `order` value. Unique orders per
  key turn the four-tier cascade into 4xN fallback levels.
- Do not commit `.env`, logs, backups, or generated configs.

## Code style

- Python: 4 spaces, type hints where practical, stdlib only for scripts, Ruff
  clean.
- PowerShell: `$ErrorActionPreference = "Stop"` and approved verbs.
- Shell: POSIX `sh`, `set -eu`, quote variables.
- Keep docs and code comments in English.

## Pull requests

- Keep one logical change per pull request.
- Update the README or CHANGELOG when behavior changes.
- Make sure CI passes.
- Describe how you tested the change, including the platform.

## Commit messages

Use the imperative mood. Conventional Commits are welcome but not required:

```text
feat: add per-client virtual keys
fix: handle quoted values in .env loader
docs: clarify AQ. key format
```

## Security

Do not report vulnerabilities in public issues. See [SECURITY.md](SECURITY.md).
