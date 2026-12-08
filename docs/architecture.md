# How it works

<img src="assets/architecture.svg" alt="Request flow" width="100%" />

## Request flow

1. A client sends an OpenAI-compatible request to
   `POST /v1/chat/completions` with `model: gemini-free-cascade`.
2. LiteLLM authenticates the bearer token against `LITELLM_MASTER_KEY`.
3. The router evaluates deployments in `order` sequence. Pre-call checks reject
   a deployment that is over its configured RPM/TPM/RPD quota.
4. The request goes to Gemini. A successful response is returned and may be
   cached.
5. On a retryable failure, the router skips cooling-down deployments and tries
   the next eligible tier.

The same proxy also exposes:

| Endpoint | Purpose |
| --- | --- |
| `POST /v1/chat/completions` | Chat completions, including streaming. |
| `GET /v1/models` | Lists the public model alias. |
| `GET /health/liveliness` | Liveness probe used by Docker and clients. |
| `GET /metrics` | Opt-in Prometheus metrics; Bearer master key required. |

## Fallback matrix

| Upstream result | Behavior |
| --- | --- |
| `200` | Return the response. |
| `429` rate limit | Try the next tier; apply cooldown. |
| `5xx` | Try the next tier; apply cooldown. |
| Timeout / connection error | Try the next tier; apply cooldown. |
| `400` request error | Normally not retryable; fix the request. |
| `401/403` key error | Not fixed by another tier; check the key. |
| `404` model error | Check the model ID and account access. |

Exact behavior is configured by `router_settings`; see [Configuration](configuration.md).

## Cache

The cache is LiteLLM's local in-memory cache. It reduces repeated calls but is
not shared across processes or machines. Requests with distinct prompts are not
deduplicated.

## Why a fake upstream exists

`demo/fake_gemini.py` is a small OpenAI-compatible FastAPI service. It returns
deterministic content and can inject 429/500/503 errors. The integration tests
run the real LiteLLM proxy against it, so they assert actual fallback, cooldown,
cache, streaming, and auth behavior without spending API quota or requiring a
network connection.

## Reliability model

This is a single-process local proxy, not a distributed gateway. Its guarantees
apply within one process:

- In-memory cache and cooldown reset on restart.
- Multiple replicas do not share quota accounting or cache.
- Windows scripts manage one process; use a process supervisor for production.
- For higher availability, run the container behind a supervised, TLS-enabled
  reverse proxy and use an external secret store.
