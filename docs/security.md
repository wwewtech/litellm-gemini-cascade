# Security

This is a local, single-user proxy. It is not a hardened multi-tenant gateway.

## Secrets

- Keep `GEMINI_API_KEY_*` and `LITELLM_MASTER_KEY` in `.env`, outside version
  control. `.env` is gitignored.
- On Windows, restrict the file to your user:

  ```powershell
  icacls .env /inheritance:r /grant:r "$env:USERNAME:(R)"
  ```

- Generate a strong master key instead of using the example:

  ```powershell
  [guid]::NewGuid().ToString("N")
  ```

- Rotate a key if it appears in logs, screenshots, an issue, or a CI artifact.
- Never commit `config.generated.yaml`; it contains references, not values, but
  still describes your deployment.

## Network exposure

- The proxy binds to `127.0.0.1` by default. Docker publishes the port only on
  loopback.
- There is no built-in TLS. If you expose the proxy, terminate TLS at a reverse
  proxy and add network access controls.
- All clients share one master key. Per-client virtual keys and budgets are on
  the roadmap; until then, do not treat this as a public gateway.
- `/metrics` requires `Authorization: Bearer $LITELLM_MASTER_KEY` by default.
  Keep it enabled, and do not expose the LiteLLM admin UI or metrics endpoints
  without authentication.

## Logs and data

- Prompts and completions can appear in `litellm.log` and container logs.
  Redact logs before sharing.
- The in-memory cache is not encrypted and is lost on restart.
- The proxy sends prompts to the upstream Gemini API. Review Google's data
  handling terms for your use case.
- The integration tests use a local fake upstream; they send no prompts to
  Google.

## Dependency and supply-chain checks

The repository runs:

- `ruff` and unit/integration tests on pull requests;
- `pip-audit` against `requirements.txt`;
- Gitleaks secret scanning with full history;
- config validation and a Docker smoke test;
- ShellCheck, Hadolint, and Actionlint.

Release images are built with provenance and an SBOM.

## Reporting a vulnerability

Please do not open a public issue for an exploitable problem. Follow
[SECURITY.md](https://github.com/wwewtech/litellm-gemini-cascade/blob/main/SECURITY.md)
to report it privately.
