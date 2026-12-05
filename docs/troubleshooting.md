# Troubleshooting

Start with the doctor:

```bash
python cascade_doctor.py
```

It checks config structure, environment references, cache/quota settings, and,
if the proxy is running, the health and models endpoints.

## 401 Unauthorized

The client key must equal `LITELLM_MASTER_KEY` from `.env`.

```bash
curl -H "Authorization: Bearer sk-local-litellm" \
  http://127.0.0.1:4000/v1/models
```

If you changed the key, restart the proxy and update every client.

## 404 model not found

Use the alias `gemini-free-cascade`, not an upstream Gemini model ID. If the
alias is present but upstream returns 404, your account may not have access to
the configured model. Check AI Studio and update `config.yaml` plus the `TIERS`
table in `generate_config.py`.

## 429 or empty completion

The configured RPM/TPM/RPD limit was reached, or the upstream model is
temporarily unavailable. Wait for the daily reset, check AI Studio quota, or add
a key from a project you are authorized to use. Fallback only helps when another
tier has capacity.

## 400 FAILED_PRECONDITION: User location is not supported

Gemini restricts some countries and datacenter IP ranges. Change egress to a
supported region and verify with `python cascade_doctor.py`.

## Fallback is not happening

- Check that deployment orders are 1, 2, 3, 4 and that `max_fallbacks` is at
  least the number of tiers.
- Make sure all deployments share the single alias.
- A `400`, `401`, or `404` is not normally fixed by another tier.
- A deployment in cooldown is skipped; wait for `cooldown_time` or restart.

## Docker container is unhealthy

```bash
docker compose logs -f litellm
docker compose run --rm --entrypoint litellm litellm \
  --config /app/config.yaml --validate_config
```

Confirm `.env` exists and contains both `LITELLM_MASTER_KEY` and
`GEMINI_API_KEY_1`.

## Proxy does not start

Check `litellm.log`. Validate the YAML:

```powershell
.\.venv\Scripts\litellm --config config.yaml --validate_config
```

If `config.generated.yaml` exists, it takes precedence on Windows; validate that
file instead or delete it to return to the default config.

## Port 4000 is already in use

```powershell
Get-NetTCPConnection -LocalPort 4000 -State Listen
```

Stop the listener or change the port and client base URL.

## Old keys after editing .env

Regenerate the multi-key config:

```bash
python generate_config.py --keys auto
```

Then restart. Delete `config.generated.yaml` to use `config.yaml`.

## Getting help

Open a [discussion](https://github.com/wwewtech/litellm-gemini-cascade/discussions)
or an issue. Include the doctor JSON output with secrets removed and the
relevant log lines.
