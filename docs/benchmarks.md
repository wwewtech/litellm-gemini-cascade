# Benchmarks

The benchmark measures **proxy overhead on a local machine**, not Gemini model
latency. It starts the deterministic demo upstream and a real LiteLLM proxy, then
sends unique requests through each path. No paid API calls are made.

## Run it

```bash
python -m benchmarks.bench_proxy --requests 100 --concurrency 8 --markdown
```

For a deployed proxy, use a real prompt volume and your own key:

```bash
python -m benchmarks.bench_proxy \
  --url http://127.0.0.1:4000 \
  --api-key "$LITELLM_MASTER_KEY" \
  --model gemini-free-cascade \
  --requests 100 --concurrency 4
```

## Local result

Measured on Windows 11, Python 3.13, LiteLLM 1.111.1, 100 requests, concurrency
8, local demo upstream:

| Path | p50 | p95 | mean | req/s |
| --- | ---: | ---: | ---: | ---: |
| upstream (direct) | 7.9 ms | 17.5 ms | 8.3 ms | 324.1 |
| proxy (LiteLLM) | 112.6 ms | 120.3 ms | 109.4 ms | 62.8 |

The difference is routing, authentication, quota checks, cache lookup, and
LiteLLM's Python overhead. It is not a prediction of production latency. Real
latency is dominated by the selected Gemini model, network distance, and prompt
size; measure against your deployment with real requests.

With concurrency 4 on the same machine, the proxy measured 58.9 ms p50 and
50.6 req/s; concurrency changes queueing and throughput substantially. Use the
same concurrency for before/after comparisons.

## Cost model

- Requests served within the configured free-tier RPM/TPM/RPD limits incur no
  per-token charge from this project.
- Google may bill or reject requests according to the key/project terms; this
  project cannot guarantee free usage.
- Adding more keys does not create quota. Keys in the same project share quota.
- The cache can avoid duplicate upstream calls, but only for identical requests
  within the same process and TTL.
- Fallback may use a different model with a different price and quota. Check the
  current Gemini pricing and your own project limits before relying on a tier.

## Fallback correctness

The integration tests assert the behavior that matters for reliability:

- tier 1 succeeds on a normal request;
- a 429 on tier 1 is served by tier 2;
- a cooled-down tier 1 is skipped on the next request;
- an identical cached prompt does not hit upstream again;
- streaming works after fallback;
- a 5xx falls back once without retrying the same tier.

Run them locally with:

```bash
python -m pytest tests/integration -v -m integration
```

They use `demo/fake_gemini.py`, so they are deterministic and do not consume
quota.
