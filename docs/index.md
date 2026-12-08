# LiteLLM Gemini Cascade

<p align="center">
  <img src="assets/logo.svg" alt="LiteLLM Gemini Cascade" width="120" />
</p>

**One OpenAI-compatible endpoint. Four Gemini tiers. Automatic fallback.**

[![CI](https://github.com/wwewtech/litellm-gemini-cascade/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wwewtech/litellm-gemini-cascade/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/wwewtech/litellm-gemini-cascade/blob/main/LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)

LiteLLM Gemini Cascade is a local, BYOK proxy that puts several Gemini models
behind a single alias: `gemini-free-cascade`. Clients keep using the OpenAI
API. When a tier is rate-limited, times out, or fails, LiteLLM moves to the
next tier instead of returning an error.

## Why it exists

- **One endpoint for every client.** OpenCode, the OpenAI SDK, Continue,
  LangChain, and any OpenAI-compatible tool use the same base URL.
- **Free-tier aware.** Configured RPM, TPM, and RPD limits are checked before a
  request reaches Google.
- **Fallback instead of failure.** A 429, 5xx, or timeout on one tier can be
  served by the next tier.
- **Local-first.** The proxy binds to `127.0.0.1` by default and reads keys
  from `.env`.
- **Reproducible tests.** A deterministic upstream exercises fallback, cache,
  streaming, and authentication without using a real API key.

## 60-second quickstart

```bash
git clone https://github.com/wwewtech/litellm-gemini-cascade.git
cd litellm-gemini-cascade
cp .env.example .env
# edit .env: GEMINI_API_KEY_1 and LITELLM_MASTER_KEY
docker compose up -d --build
```

```bash
curl http://127.0.0.1:4000/v1/chat/completions \
  -H "Authorization: Bearer sk-local-litellm" \
  -H "Content-Type: application/json" \
  -d '{"model":"gemini-free-cascade","messages":[{"role":"user","content":"Say hello"}]}'
```

Windows without Docker:

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
Copy-Item .env.example .env
# edit .env
powershell -ExecutionPolicy Bypass -File .\restart-litellm.ps1
python cascade_doctor.py
```

Next: [Quickstart](quickstart.md) · [Configuration](configuration.md) ·
[Clients](clients.md) · [Troubleshooting](troubleshooting.md).

## How the cascade works

<img src="assets/architecture.svg" alt="Client to proxy to four Gemini tiers" width="100%" />

Requests go to tier 1 first. A rate limit, timeout, or upstream error triggers a
fallback to the next order; successful responses are cached. See
[How it works](architecture.md) for the error matrix and cache/cooldown details.

## Project status

The project is actively maintained. The core proxy, Windows scripts, Docker
image, tests, and docs are stable. Opt-in Prometheus metrics are available (see
[Metrics](metrics.md)); per-client virtual keys are on the
[roadmap](https://github.com/wwewtech/litellm-gemini-cascade/blob/main/ROADMAP.md).

## Responsible use

This is a bring-your-own-key router, not a way to obtain free access. Use only
keys and projects you are authorized to use, and comply with the Gemini API
terms. One key is the recommended default. The software is provided as-is,
without warranty.
