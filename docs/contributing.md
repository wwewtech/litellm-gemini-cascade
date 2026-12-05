# Contributing

See the repository
[CONTRIBUTING.md](https://github.com/wwewtech/litellm-gemini-cascade/blob/main/CONTRIBUTING.md)
for setup and pull request guidelines. By participating, you agree to follow the
[Code of Conduct](https://github.com/wwewtech/litellm-gemini-cascade/blob/main/CODE_OF_CONDUCT.md).

## Development setup

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
```

On Windows use `.\.venv\Scripts\pip.exe`.

## Checks

```bash
python -m ruff check .
python -m pytest tests -m "not integration" --cov=generate_config --cov=cascade_doctor
python -m pytest tests/integration -v -m integration
python generate_config.py --keys 6 --output /tmp/config.generated.yaml
litellm --config config.yaml --validate_config
```

Integration tests need the proxy and test dependencies, but no real API key.
They start the deterministic upstream and the real LiteLLM proxy on free local
ports.

## Docs

```bash
python -m pip install -r requirements-docs.txt
mkdocs serve
```

Build with warnings as errors before opening a docs PR:

```bash
mkdocs build --strict
```

## Pull requests

- Keep the public model alias `gemini-free-cascade` stable.
- Preserve branch-protection check names; the `Tests` job is required on `main`.
- Add tests for behavior changes, especially fallback and quota logic.
- Do not commit `.env`, `config.generated.yaml`, logs, or API keys.
- Update `README.md`, `docs/`, and `CHANGELOG.md` when behavior changes.
