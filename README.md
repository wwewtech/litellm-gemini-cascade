<div align="center">

<img src="assets/banner.svg" alt="LiteLLM Gemini Cascade" width="100%" />

[![CI](https://github.com/wwewtech/litellm-gemini-cascade/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wwewtech/litellm-gemini-cascade/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![LiteLLM 1.111.1](https://img.shields.io/badge/LiteLLM-1.111.1-green.svg)](https://github.com/BerriAI/litellm)
[![Docker ready](https://img.shields.io/badge/Docker-ready-2496ED.svg?logo=docker&logoColor=white)](docker-compose.yml)
[![GHCR](https://img.shields.io/badge/GHCR-package-2496ED.svg?logo=github)](https://github.com/wwewtech/litellm-gemini-cascade/pkgs/container/litellm-gemini-cascade)
[![Docs](https://img.shields.io/badge/docs-live-6f42c1.svg)](https://wwewtech.github.io/litellm-gemini-cascade/)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Discussions](https://img.shields.io/badge/Discussions-open-6f42c1.svg?logo=github)](https://github.com/wwewtech/litellm-gemini-cascade/discussions)

**One OpenAI-compatible endpoint. Four Gemini tiers. Optional multi-key failover.**

<a href="#quick-start">Quick start</a> В·
<a href="#docker">Docker</a> В·
<a href="https://wwewtech.github.io/litellm-gemini-cascade/">Docs</a> В·
<a href="#configuration">Configuration</a> В·
<a href="#optional-multi-key-mode">Multi-key</a> В·
<a href="#client-integration">Examples</a> В·
<a href="#security">Security</a> В·
<a href="CONTRIBUTING.md">Contributing</a>

</div>

---

## Why use it

- **One stable alias** for OpenCode, the OpenAI SDK, or any OpenAI-compatible client.
- **OpenAI-compatible API** at `/v1/chat/completions` and `/v1/models`, including streaming.
- **Automatic fallback** when a model is rate-limited, times out, or is unavailable.
- **Pre-call quota guard** for RPM and RPD, before a request reaches Google.
- **In-memory prompt cache** for repeated requests.
- **Optional multi-key load balancing** across deployments in the same tier.
- **Local-first**: the proxy binds to `127.0.0.1` and reads secrets from `.env`.
- **Windows native or Docker** on Windows, Linux, and macOS.

This is a bring-your-own-key (BYOK) tool. It does not create accounts, projects, or keys for you. One Gemini API key is enough to start.

<img src="assets/demo.gif" alt="Terminal demo: doctor checks, health check, and an OpenAI-compatible chat completion" width="100%" />

*34-second terminal demo: doctor checks, health check, and a chat completion through the local proxy.*

Full documentation: **[wwewtech.github.io/litellm-gemini-cascade](https://wwewtech.github.io/litellm-gemini-cascade/)**. Run `python cascade_doctor.py` to validate a config, and `python -m benchmarks.bench_proxy` to measure local proxy overhead.

---

## Contents

- [Why use it](#why-use-it)
- [How it works](#how-it-works)
- [Quick start](#quick-start)
- [Docker](#docker)
- [Linux systemd](#linux-systemd)
- [Configuration](#configuration)
- [Optional multi-key mode](#optional-multi-key-mode)
- [Client integration](#client-integration)
- [Doctor and benchmarks](#doctor-and-benchmarks)
- [Metrics](docs/metrics.md)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [Roadmap](#roadmap)
- [Legal and responsible use](#legal-and-responsible-use)
- [Acknowledgements](#acknowledgements)
- [License](#license)

---

## How it works

<img src="assets/architecture.svg" alt="Request flow: client to LiteLLM proxy to four Gemini tiers" width="100%" />

The proxy exposes a single model alias, `gemini-free-cascade`, and routes each request in priority order:

1. **Gemini 4 Hydrogen** вЂ” strongest reasoning
2. **Gemini 3.8 Flash** вЂ” balanced fallback
3. **Gemini 3.6 Flash** вЂ” balanced fallback
4. **Gemini 3.5 Flash-Lite** вЂ” high daily quota

The model IDs above are examples from the author's AI Studio account. If your account exposes different IDs, update `config.yaml` and the `TIERS` table in `generate_config.py`, then run the tests.

The proxy exposes `/v1/chat/completions` and `/v1/models`; health checks use `/health/liveliness`. Opt-in Prometheus metrics are served at `/metrics` with Bearer auth when generated with `--metrics`; see [Metrics](docs/metrics.md).

The shipped `config.yaml` uses **one key and four deployments**. If you add more keys, each tier gets one deployment per key and LiteLLM load-balances within the tier. Keep every deployment in a tier on the same `order` value; a unique order per key creates 4xN fallback levels and can exhaust LiteLLM's fallback budget.

---

## Quick start

### Windows (native)

**Prerequisites:** Windows 10/11, PowerShell 5.1+, Python 3.10+, and one Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

```powershell
git clone https://github.com/wwewtech/litellm-gemini-cascade.git
cd litellm-gemini-cascade

python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set at least:

```env
GEMINI_API_KEY_1=AQ...
LITELLM_MASTER_KEY=sk-local-litellm
```

Use the full key from the **Copy key** action in AI Studio. Current AI Studio keys can start with `AQ.` and are 53 characters; older keys start with `AIza` and are 39 characters. The shortened value shown in the key list will not work.

Start and verify:

```powershell
powershell -ExecutionPolicy Bypass -File .\restart-litellm.ps1
powershell -ExecutionPolicy Bypass -File .\verify-litellm.ps1
python cascade_doctor.py
```

Optional Windows autostart:

```powershell
powershell -ExecutionPolicy Bypass -File .\install-autostart.ps1
```

Remove it later with:

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall-autostart.ps1
```

### Manual start

```powershell
.\.venv\Scripts\litellm --config config.yaml --host 127.0.0.1 --port 4000
```

The manual command assumes `GEMINI_API_KEY_1` and `LITELLM_MASTER_KEY` are already in the environment. `start-litellm.ps1` loads `.env` for you, rotates `litellm.log` above 5 MB, prefers `config.generated.yaml` when it exists, and accepts `-Config` for a custom file:

```powershell
powershell -ExecutionPolicy Bypass -File .\start-litellm.ps1 -Config .\my-config.yaml
```

`restart-litellm.ps1` accepts the same `-Config` parameter.

---

## Docker

Docker is the recommended path on Linux and macOS, and works on Windows with Docker Desktop.

**Prerequisites:** Docker Desktop or Docker Engine with Compose v2.

```bash
cp .env.example .env
# edit .env: set GEMINI_API_KEY_1 and LITELLM_MASTER_KEY

docker compose up -d --build
docker compose logs -f litellm
```

Prebuilt multi-arch images are published to GHCR on each release:

```bash
docker run --rm --env-file .env -p 127.0.0.1:4000:4000 \
  -v "$PWD/config.yaml:/app/config.yaml:ro" \
  ghcr.io/wwewtech/litellm-gemini-cascade:latest
```

The compose file publishes the proxy on `127.0.0.1:4000` only and mounts `config.yaml` read-only. The container runs as a non-root user, drops Linux capabilities, and enables `no-new-privileges`. If you generated a multi-key config, start with the override so the container can pick it up:

```bash
docker compose -f docker-compose.yml -f docker-compose.multi-key.yml up -d --build
```

Verify:

```bash
curl http://127.0.0.1:4000/v1/chat/completions \
  -H "Authorization: Bearer sk-local-litellm" \
  -H "Content-Type: application/json" \
  -d '{"model":"gemini-free-cascade","messages":[{"role":"user","content":"Ping"}]}'
```

Stop:

```bash
docker compose down
```

If you started with the multi-key override, pass the same `-f` flags to `down`:

```bash
docker compose -f docker-compose.yml -f docker-compose.multi-key.yml down
```

---

## Linux systemd

For a long-running Linux deployment, use the example unit. It runs the proxy
from `/opt/litellm-gemini-cascade` as a dedicated user, binds to
`127.0.0.1:4000`, sources `.env`, and restarts on failure.

See [`deploy/systemd/README.md`](deploy/systemd/README.md) for installation,
logs, and multi-key mode.

---

## Configuration

The default `config.yaml` is intentionally conservative: one key, four tiers, and quotas matching a typical free-tier project. Tune the values to your own limits.

| Setting | Where | Purpose |
| --- | --- | --- |
| `model_name` | `model_list` | Public alias: `gemini-free-cascade` |
| `order` | `litellm_params` | Tier priority `1` to `4`; same order is load-balanced |
| `rpm`, `tpm`, `rpd` | `litellm_params` | Per-deployment quotas, enforced before the upstream call |
| `daily_reset_time` | `litellm_params` | UTC hour when daily counters reset (`08:00` in the shipped config) |
| `timeout` | `litellm_params` | Per-request timeout |
| `cooldown_time` | `litellm_params` / `router_settings` | How long a failed deployment is skipped |
| `num_retries`, `retry_policy` | `router_settings` | Retries per error type |
| `max_fallbacks` | `router_settings` | Fallback hop limit |
| `cache`, `cache_params` | `litellm_settings` | Local in-memory cache and TTL |
| `master_key` | `general_settings` | Client authentication |

After editing `config.yaml`, restart the proxy with `.\restart-litellm.ps1` (native) or `docker compose up -d --force-recreate` (Docker).

### Environment variables

| Variable | Required | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY_1` | Yes | Primary Gemini API key. |
| `GEMINI_API_KEY_2..N` | No | Additional keys for multi-key mode. |
| `LITELLM_MASTER_KEY` | Yes | Client authentication key for the proxy. |
| `CONFIG_FILE` | Docker only | Override the config path inside the container. |
| `HOST`, `PORT` | Docker only | Override the container bind address and port (update the compose port mapping too). |

`config.yaml` and `config.generated.yaml` reference keys through `os.environ/...`; no key values are stored in the repository.

### Default capacity: one key

| Tier | `order` | Model | Configured quota | Role |
| :--- | :---: | :--- | :--- | :--- |
| **Tier 1** | `1` | `gemini/gemini-4-hydrogen` | 5 RPM / 250k TPM / 20 RPD | Strongest reasoning |
| **Tier 2** | `2` | `gemini/gemini-3.8-flash` | 5 RPM / 250k TPM / 20 RPD | First fallback |
| **Tier 3** | `3` | `gemini/gemini-3.6-flash` | 5 RPM / 250k TPM / 20 RPD | Second fallback |
| **Tier 4** | `4` | `gemini/gemini-3.5-flash-lite` | 10 RPM / 250k TPM / 500 RPD | High daily quota |

**Configured headroom with one key:** up to **25 RPM across the four models** and **560 RPD** (20 + 20 + 20 + 500).

Free-tier quotas are per project and per model, and Google can change them. The proxy enforces only the numbers in `config.yaml`. Check the current limits in Google AI Studio before relying on them.

---

## Optional multi-key mode

Each additional key adds one deployment to each tier. With N keys from N separate projects, the configured headroom becomes roughly **N x 25 RPM** and **N x 560 RPD**. Keys in the same project share quota, so they do not multiply it.

Add the keys to `.env`:

```env
GEMINI_API_KEY_2=AQ...
GEMINI_API_KEY_3=AQ...
```

Generate a multi-key config:

```powershell
# Explicit count
python generate_config.py --keys 6

# Or read active GEMINI_API_KEY_1..N values from .env
python generate_config.py --keys auto
```

Keys must be contiguous from `1`; the generator rejects gaps. The script writes `config.generated.yaml` (gitignored, environment references only) and prints the deployment count. `start-litellm.ps1` automatically prefers it when it exists; otherwise it uses the single-key `config.yaml`. Delete `config.generated.yaml` to return to the default.

The generated config references `GEMINI_API_KEY_1..N`; make sure those values exist in `.env`. Docker-only users can generate the file on the host with Python 3.10+ and then use the multi-key compose override.

Only use additional keys and projects you are authorized to use. The project does not help create accounts or bypass provider limits.

---

## Client integration

Any OpenAI-compatible client needs the base URL `http://127.0.0.1:4000/v1`, the master key, and the model alias `gemini-free-cascade`.

Ready-to-copy files live in [`examples/`](examples/).

### OpenCode

```jsonc
{
  "model": "litellm/gemini-free-cascade",
  "provider": {
    "litellm": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "LiteLLM (Gemini Free Cascade)",
      "options": {
        "baseURL": "http://127.0.0.1:4000/v1",
        "apiKey": "sk-local-litellm"
      },
      "models": {
        "gemini-free-cascade": {
          "name": "Gemini Cascade (Hydrogen -> 3.8 -> 3.6 -> Flash-Lite)"
        }
      }
    }
  }
}
```

Full file: [`examples/opencode.jsonc`](examples/opencode.jsonc). If you changed `LITELLM_MASTER_KEY`, update `apiKey` to match.

### Python

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:4000/v1",
    api_key="sk-local-litellm",
)

response = client.chat.completions.create(
    model="gemini-free-cascade",
    messages=[{"role": "user", "content": "Write a quick Rust function to reverse a string."}],
)

print(response.choices[0].message.content)
```

Full file: [`examples/python_client.py`](examples/python_client.py).

### cURL

```bash
curl http://127.0.0.1:4000/v1/chat/completions \
  -H "Authorization: Bearer sk-local-litellm" \
  -H "Content-Type: application/json" \
  -d '{"model":"gemini-free-cascade","messages":[{"role":"user","content":"Ping"}]}'
```

Full file: [`examples/curl.sh`](examples/curl.sh).

---

## Doctor and benchmarks

Validate config, environment references, cache/quota settings, and a running proxy:

```bash
python cascade_doctor.py
python cascade_doctor.py --offline
python cascade_doctor.py --json
```

Measure local proxy overhead with a deterministic upstream, no API calls:

```bash
python -m benchmarks.bench_proxy --requests 100 --concurrency 8 --markdown
```

Measured on Windows 11, Python 3.13, 100 requests at concurrency 8: the local
upstream had p50 7.9 ms; the proxy had p50 112.6 ms (62.8 req/s). This is proxy
overhead, not Gemini latency. Details and cost notes are in
[docs/benchmarks.md](docs/benchmarks.md).

---

## Security

This is a local, single-user proxy, not a hardened multi-tenant gateway.

- The proxy binds to `127.0.0.1`. Do not expose it on `0.0.0.0` without a TLS-terminating reverse proxy, per-client authentication, and network access controls. The proxy has no built-in TLS.
- The master key is shared by all clients. Per-client virtual keys and budgets are on the roadmap.
- `.env` is gitignored. Keep it out of archives, screenshots, and issues. On Windows you can restrict it to your user:

  ```powershell
  icacls .env /inheritance:r /grant:r "$env:USERNAME:(R)"
  ```

- Change `LITELLM_MASTER_KEY` from the example value if you expose the proxy beyond your own account:

  ```powershell
  [guid]::NewGuid().ToString("N")
  ```

- Logs can contain prompts and completions. Redact them before sharing.
- Docker publishes the port on `127.0.0.1` only, runs the container as a non-root user, drops Linux capabilities, and enables `no-new-privileges`.
- The repository contains no API keys. `config.generated.yaml` contains only environment-variable references.

Please report vulnerabilities privately. See [SECURITY.md](SECURITY.md).

---

## Troubleshooting

<details>
<summary><b>400 FAILED_PRECONDITION: User location is not supported</b></summary>

Google Gemini restricts access in some countries and datacenter IP ranges. If your egress IP changes to an unsupported region, Gemini returns a 400 error. Switch to a supported region and run `.\verify-litellm.ps1`.
</details>

<details>
<summary><b>401 / 403 with a new AQ. key</b></summary>

New AI Studio keys can start with `AQ.` and are valid. Make sure you copied the **full key** via **Copy key** (current `AQ.` keys are 53 characters; older `AIza` keys are 39), not the shortened value shown in the key list. Also confirm the key is allowed to use the model in `config.yaml`.
</details>

<details>
<summary><b>429 or empty completion</b></summary>

The configured RPM/RPD limit was reached or the upstream model is temporarily unavailable. Wait for the daily reset, check the Google AI Studio quota page, or optionally add another key from a project you are authorized to use. `verify-litellm.ps1` prints the upstream error body.
</details>

<details>
<summary><b>How do I add more keys?</b></summary>

1. Add `GEMINI_API_KEY_2..N` to `.env`.
2. Run `python generate_config.py --keys N` (or `--keys auto`).
3. Run `.\restart-litellm.ps1`.

Keep all keys in a tier on the same `order` value. `verify-litellm.ps1` automatically detects every `GEMINI_API_KEY_N`.
</details>

<details>
<summary><b>Docker container is unhealthy</b></summary>

Check `docker compose logs -f litellm`. Make sure `.env` exists and contains `LITELLM_MASTER_KEY` and at least `GEMINI_API_KEY_1`. Validate the config with:

```bash
docker compose run --rm --entrypoint litellm litellm --config /app/config.yaml --validate_config
```
</details>

<details>
<summary><b>The proxy does not start</b></summary>

Check `litellm.log` in the repository root. Make sure `.venv\Scripts\litellm.exe` exists, `.env` contains `LITELLM_MASTER_KEY`, and `config.yaml` or `config.generated.yaml` is valid YAML. Validate with:

```powershell
.\.venv\Scripts\litellm --config config.yaml --validate_config
```

If you use `config.generated.yaml`, validate that file instead.
</details>

<details>
<summary><b>Port 4000 is already in use</b></summary>

Find the listener with `Get-NetTCPConnection -LocalPort 4000 -State Listen` and stop the process, or change the port in `start-litellm.ps1` and in your client base URL.
</details>

<details>
<summary><b>Old keys or models after editing .env</b></summary>

Regenerate the multi-key config with `python generate_config.py --keys auto`, or delete `config.generated.yaml` to use the single-key `config.yaml`.
</details>

<details>
<summary><b>Clients get 401 Unauthorized</b></summary>

The client `apiKey` / `Authorization: Bearer ...` value must match `LITELLM_MASTER_KEY` in `.env`.
</details>

<details>
<summary><b>404 model not found</b></summary>

The model ID in `config.yaml` may not be available to your account. Check the IDs in AI Studio, then update `config.yaml` and the `TIERS` table in `generate_config.py`.
</details>

<details>
<summary><b>Docker multi-key override fails</b></summary>

The override expects `config.generated.yaml` in the repository root. Generate it first with `python generate_config.py --keys auto`, or start with the default compose file.
</details>

<details>
<summary><b>Autostart does not start the proxy</b></summary>

Re-run `install-autostart.ps1` after moving the repository, and make sure `.env` exists. Remove the entry with `uninstall-autostart.ps1`.
</details>

---

## Contributing

Contributions are welcome: bug reports, docs, client examples, deployment recipes, and tests. Questions and deployment recipes are also welcome in [Discussions](https://github.com/wwewtech/litellm-gemini-cascade/discussions).

Key files: `config.yaml` (default), `generate_config.py` (multi-key), `cascade_doctor.py` (validation), `start-litellm.ps1` (Windows), `docker-compose.yml`, and `tests/`.

```powershell
.\.venv\Scripts\python -m pytest tests -m "not integration" --cov=generate_config --cov=cascade_doctor
.\.venv\Scripts\python -m pytest tests/integration -v -m integration
.\.venv\Scripts\litellm --config config.yaml --validate_config
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, testing, and pull request guidelines. By participating, you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md). Security reports should follow [SECURITY.md](SECURITY.md).

---

## Roadmap

- [x] Four-tier cascade with cache, quota guard, retries, and cooldowns
- [x] Single-key default and optional multi-key generator
- [x] Docker Compose, GHCR image, docs site, CI, tests, and secret scanning
- [x] Linux systemd unit
- [ ] Per-client virtual keys and budgets
- [x] Prometheus metrics (opt-in, Bearer-authenticated)
- [ ] Request tracing
- [ ] Native Linux/macOS management scripts
- [ ] Model auto-discovery from the Gemini API

See [ROADMAP.md](ROADMAP.md) for the full list and [CHANGELOG.md](CHANGELOG.md) for release notes.

---

## Legal and responsible use

This is a BYOK router, not a way to obtain free access. **One key is the recommended default.** Multiple keys are an optional feature for keys and projects you are already authorized to use.

Do not create accounts, projects, or keys to bypass quotas or evade provider limits. Free-tier quotas, model names, and provider terms can change at any time. The software is provided "as is", without warranty. You are responsible for your usage and for complying with Google's terms and the terms that apply to the keys and projects you use.

---

## Acknowledgements

Built on [LiteLLM](https://github.com/BerriAI/litellm). Gemini and Google are trademarks of Google LLC; LiteLLM is a project of BerriAI. This project is not affiliated with either.

---

## License

Distributed under the [MIT License](LICENSE).

<div align="center">
  <sub>If this saves you time, a star helps others find it.</sub>
</div>
