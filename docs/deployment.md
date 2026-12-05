# Deployment

## Docker Compose (recommended)

```bash
cp .env.example .env
# edit .env
docker compose up -d --build
```

The compose file publishes only on `127.0.0.1:4000`, mounts `config.yaml`
read-only, runs as a non-root user, and drops Linux capabilities.

Generated multi-key config:

```bash
python generate_config.py --keys auto
docker compose -f docker-compose.yml -f docker-compose.multi-key.yml up -d --build
```

## GHCR image

Releases publish a multi-arch image for `linux/amd64` and `linux/arm64`:

```bash
docker run --rm \
  --env-file .env \
  -p 127.0.0.1:4000:4000 \
  -v "$PWD/config.yaml:/app/config.yaml:ro" \
  ghcr.io/wwewtech/litellm-gemini-cascade:latest
```

Pin a release tag in production:

```bash
docker pull ghcr.io/wwewtech/litellm-gemini-cascade:1.1.0
```

Images include provenance and an SBOM. The release workflow runs on a published
GitHub release or a `v*` tag.

## Linux systemd

For a long-running host, use the provided unit:

```bash
sudo useradd --system --home /opt/litellm-gemini-cascade litellm
sudo git clone https://github.com/wwewtech/litellm-gemini-cascade.git /opt/litellm-gemini-cascade
sudo -u litellm python3 -m venv /opt/litellm-gemini-cascade/.venv
sudo -u litellm /opt/litellm-gemini-cascade/.venv/bin/pip install -r /opt/litellm-gemini-cascade/requirements.txt
sudo install -m 600 .env /opt/litellm-gemini-cascade/.env
```

See [`deploy/systemd/README.md`](https://github.com/wwewtech/litellm-gemini-cascade/blob/main/deploy/systemd/README.md)
for the unit installation and logs.

## Reverse proxy and TLS

The proxy has no built-in TLS and uses one shared master key. If you expose it
beyond localhost, put it behind a TLS-terminating reverse proxy with
authentication and network controls.

Example Caddy configuration:

```caddyfile
cascade.example.com {
    reverse_proxy 127.0.0.1:4000
}
```

Do not bind the container to `0.0.0.0` on an untrusted network without a proxy.

## Health and upgrades

- Liveness: `GET /health/liveliness` returns `200`.
- Keep `.env` outside the repository image and out of backups that are not
  access-controlled.
- Upgrade by pulling a new release tag and recreating the container. Config and
  cache are re-read on restart.
- Validate before switching traffic:

```bash
python cascade_doctor.py --offline
litellm --config config.yaml --validate_config
```

## Operational limits

- Cache and cooldown state are in-process; replicas do not share them.
- Quota accounting is per process. Running several replicas against the same
  Gemini project can exceed the provider limit even when each replica is
  configured correctly.
- Logs can contain prompts and completions; treat them as sensitive.
