# Doctor

`cascade_doctor.py` checks a config before or after starting the proxy. It is
read-only and never prints secret values, only environment variable names.

```bash
python cascade_doctor.py
python cascade_doctor.py --offline
python cascade_doctor.py --json
python cascade_doctor.py --base-url http://127.0.0.1:4000
```

On Windows use `.\.venv\Scripts\python.exe cascade_doctor.py` if the virtual
environment is not activated.

## What it checks

- The config file exists and is valid YAML with a non-empty `model_list`.
- Every deployment has `model_name`, `litellm_params.model`, and a positive
  integer `order`.
- Required environment variables are present and are not placeholders.
- Orders are contiguous from 1, and at least two fallback levels exist.
- `master_key` uses an `os.environ/...` reference.
- Cache and pre-call quota checks are enabled.
- If the proxy is running: `/health/liveliness` responds and `/v1/models`
  exposes the expected alias with the configured master key.

## Example

```text
LiteLLM Gemini Cascade doctor
[ok   ] alias gemini-free-cascade has 4 deployment(s)
[ok   ] tier orders: [1, 2, 3, 4]
[ok   ] environment variable set: GEMINI_API_KEY_1
[ok   ] environment variable set: LITELLM_MASTER_KEY
[ok   ] cache enabled: local, ttl=3600s
[ok   ] pre-call quota checks enabled
[ok   ] proxy healthy (health=200)
[ok   ] /v1/models exposes: gemini-free-cascade

Config looks good.
```

If the proxy is not running, the HTTP checks are warnings, not hard failures:

```bash
python cascade_doctor.py --offline
```

Use `--json` in scripts:

```json
{
  "ok": true,
  "errors": [],
  "warnings": [],
  "checks": [],
  "summary": {
    "alias": ["gemini-free-cascade"],
    "deployments": 4,
    "tiers": [1, 2, 3, 4]
  }
}
```

The JSON output also includes the full `checks` array and config/env paths.

## Exit codes

| Code | Meaning |
| ---: | --- |
| `0` | No errors. Warnings may still be present. |
| `1` | At least one blocking config or authentication problem. |

## When to run it

- After editing `config.yaml` or `.env`.
- Before opening an issue: include the JSON output with secrets removed
  (the tool does not include secret values, but review paths and warnings).
- In deployment health checks, with `--offline` for config-only validation.
