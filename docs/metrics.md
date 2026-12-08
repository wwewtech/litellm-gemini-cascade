# Metrics

LiteLLM exposes an opt-in Prometheus `/metrics` endpoint. This project enables
it through the config generator, so the checked-in `config.yaml` stays
metrics-free and the endpoint is never enabled by accident.

## Enable metrics

Generate a config with the Prometheus callback:

```bash
python generate_config.py --keys auto --metrics
```

Restart the proxy with `.\restart-litellm.ps1` or `docker compose up -d --build`.
The generated `config.generated.yaml` adds:

- the `prometheus` callback;
- `require_auth_for_metrics_endpoint: true`;
- a small label exclusion list that keeps cardinality bounded.

The generator excludes `client_ip`, `user_agent`, `end_user`, `user`, and
`user_email`. Edit `PROMETHEUS_EXCLUDE_LABELS` in `generate_config.py` if you
need those labels.

## Security

`/metrics` requires `Authorization: Bearer $LITELLM_MASTER_KEY` by default.
Keep it enabled. Docker Compose publishes the proxy only on `127.0.0.1:4000`;
do not expose `/metrics` through a public ingress.

This project does not use a separate metrics port (`--prometheus_metrics_port`):
that listener has no authentication.

## Prometheus scrape config

```yaml
scrape_configs:
  - job_name: litellm-gemini-cascade
    metrics_path: /metrics/
    authorization:
      type: Bearer
      credentials: sk-your-master-key
    static_configs:
      - targets: ["127.0.0.1:4000"]
```

The trailing slash skips LiteLLM's 307 redirect from `/metrics` to `/metrics/`.

If Prometheus runs in Docker, use `host.docker.internal:4000` (Docker Desktop)
or a shared network, and keep the proxy port bound to loopback on the host.

## Metrics used by the dashboard

| Signal | Metric |
| --- | --- |
| Requests | `litellm_proxy_total_requests_metric_total` |
| Failures | `litellm_proxy_failed_requests_metric_total` |
| Quota rejections | `litellm_proxy_failed_requests_metric_total{exception_status="429"}` |
| Fallbacks | `litellm_deployment_successful_fallbacks_total`, `litellm_deployment_failed_fallbacks_total` |
| Cooldowns | `litellm_deployment_cooled_down_total` |
| Latency | `litellm_request_total_latency_metric_bucket` |
| Cache | `litellm_cache_hits_metric_total`, `litellm_cache_misses_metric_total` |
| Remaining quota | `litellm_remaining_requests_metric`, `litellm_remaining_tokens_metric` |
| Deployment health | `litellm_deployment_state` |

Counters carry the `_total` suffix that `prometheus_client` adds, and the latency
histogram exposes `_bucket` series for `histogram_quantile`.

## PromQL examples

```promql
# Request rate by status
sum by (status_code) (rate(litellm_proxy_total_requests_metric_total[$__rate_interval]))

# Quota rejections per second
sum(rate(litellm_proxy_failed_requests_metric_total{exception_status="429"}[$__rate_interval]))

# p95 end-to-end latency by model
histogram_quantile(0.95, sum by (le, litellm_model_name) (rate(litellm_request_total_latency_metric_bucket[$__rate_interval])))

# Cache hits per second
sum(rate(litellm_cache_hits_metric_total[$__rate_interval]))

# Cache misses per second (emitted when LiteLLM reports an explicit miss)
sum(rate(litellm_cache_misses_metric_total[$__rate_interval]))
```

## Grafana

Import
[`dashboards/litellm-gemini-cascade.json`](https://github.com/wwewtech/litellm-gemini-cascade/blob/main/dashboards/litellm-gemini-cascade.json)
in Grafana, then pick the Prometheus data source. The dashboard shows request
and error rates, quota rejections, fallback and cooldown activity, p95 latency,
cache hits, remaining quota, and deployment state.

Metrics are in memory and reset when the proxy restarts. They are not a
replacement for LiteLLM spend logs or request tracing.
