# Configuration

The shipped `config.yaml` is conservative: one Gemini key and four deployments
with the same model alias. Every deployment is one tier.

## Default tiers

| Tier | `order` | Example model | Configured quota | Role |
| :--- | :---: | :--- | :--- | :--- |
| 1 | `1` | `gemini/gemini-4-hydrogen` | 5 RPM / 250k TPM / 20 RPD | Strongest reasoning |
| 2 | `2` | `gemini/gemini-3.8-flash` | 5 RPM / 250k TPM / 20 RPD | First fallback |
| 3 | `3` | `gemini/gemini-3.6-flash` | 5 RPM / 250k TPM / 20 RPD | Second fallback |
| 4 | `4` | `gemini/gemini-3.5-flash-lite` | 10 RPM / 250k TPM / 500 RPD | Daily headroom |

The configured one-key headroom is about **25 RPM and 560 RPD** across tiers.
Free-tier quotas are per project and per model, and Google can change them.
The proxy enforces only the numbers in `config.yaml`; check AI Studio for the
current values.

## Key settings

| Setting | Location | Purpose |
| --- | --- | --- |
| `model_name` | `model_list[]` | Public alias. Keep it `gemini-free-cascade`. |
| `order` | `litellm_params` | Tier priority. Lower runs first; equal values load-balance. |
| `rpm`, `tpm`, `rpd` | `litellm_params` | Per-deployment quotas checked before the call. |
| `daily_reset_time` | `litellm_params` | UTC hour for daily counters (`08:00` shipped). |
| `timeout` | `litellm_params` | Upstream request timeout in seconds. |
| `cooldown_time` | deployment / router | How long a failed deployment is skipped. |
| `num_retries` | `router_settings` | Retries inside a deployment. |
| `retry_policy` | `router_settings` | Retry allowance by error type. |
| `max_fallbacks` | `router_settings` | Maximum fallback hops. |
| `cache` | `litellm_settings` | Enable the local response cache. |
| `cache_params.type` | `litellm_settings` | `local` is in-memory and process-local. |
| `cache_params.ttl` | `litellm_settings` | Cache lifetime in seconds. |
| `master_key` | `general_settings` | Bearer token required from clients. |

### Tier orders

A deployment's `order` defines its priority. With one key, the shipped config
uses orders 1-4. With multiple keys, **all keys for the same tier must share the
same order**. For example, tier 1 with three keys has three deployments with
`order: 1`; LiteLLM load-balances among them.

If you give every key its own order, LiteLLM sees 4 x N fallback levels and may
exhaust `max_fallbacks` before reaching the last tier.

### Quotas and reset

`rpm`, `tpm`, and `rpd` are local pre-call checks. They are intentionally lower
than or equal to your provider limits. They do not replace provider enforcement.
`daily_reset_time` is expressed in UTC.

If you see repeated 429 errors, compare the configured quota with the actual
project/model limit and with usage from other applications sharing the key.

### Cache

The default cache is LiteLLM's in-memory cache. It is per process, disappears on
restart, and is not shared between replicas. Cache keys normally include the
model and prompt; identical requests can be served without reaching Gemini.
Disable it with:

```yaml
litellm_settings:
  cache: false
```

### Cooldown and retries

A failing deployment is put into cooldown for `cooldown_time` seconds. The
router can try the next tier immediately. Retries inside one deployment are
controlled separately by `num_retries` and `retry_policy`; the shipped example
keeps retries low so a quota error falls through quickly.

## Environment variables

| Variable | Required | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY_1` | Yes | Primary Gemini key. |
| `GEMINI_API_KEY_2..N` | No | Additional keys for multi-key mode. |
| `LITELLM_MASTER_KEY` | Yes | Client authentication key. |
| `CONFIG_FILE` | Docker only | Override config path in the container. |
| `HOST`, `PORT` | Docker only | Override container bind address/port. |

Never put key values directly in `config.yaml`. Use environment references:

```yaml
api_key: os.environ/GEMINI_API_KEY_1
```

## Validate changes

```bash
python cascade_doctor.py --offline
litellm --config config.yaml --validate_config
```

After editing, restart the proxy. On Windows use `.\restart-litellm.ps1`; with
Docker use `docker compose up -d --force-recreate`.

If your AI Studio account exposes different model IDs, update `config.yaml` and
the `TIERS` table in `generate_config.py`, then run the unit tests.
