"""Measure local proxy overhead without paid API calls.

The script starts the deterministic demo upstream and a real LiteLLM proxy,
then sends unique requests directly to the upstream and through the proxy.
Use the same command against a deployed proxy with --url and --api-key to
measure your own network/model latency.

    python -m benchmarks.bench_proxy --requests 100 --concurrency 4
    python -m benchmarks.bench_proxy --requests 50 --url http://host:4000 \
        --api-key "$LITELLM_MASTER_KEY" --model gemini-free-cascade
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import tempfile
import time
from pathlib import Path

import httpx

from tests.integration.harness import ALIAS, MASTER_KEY, ProxyHarness


def percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * share)))
    return ordered[index]


def summarize(latencies: list[float], wall: float) -> dict[str, float]:
    return {
        "p50_ms": percentile(latencies, 0.50) * 1000,
        "p95_ms": percentile(latencies, 0.95) * 1000,
        "mean_ms": sum(latencies) / len(latencies) * 1000,
        "rps": len(latencies) / wall,
    }


async def load(
    url: str,
    api_key: str,
    model: str,
    requests: int,
    concurrency: int,
) -> dict[str, float]:
    semaphore = asyncio.Semaphore(concurrency)
    latencies: list[float] = []
    lock = asyncio.Lock()

    async with httpx.AsyncClient(timeout=30, trust_env=False) as client:

        async def one(index: int) -> None:
            async with semaphore:
                started = time.perf_counter()
                response = await client.post(
                    url.rstrip("/") + "/v1/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": model,
                        "messages": [
                            {"role": "user", "content": f"benchmark request {index}"}
                        ],
                    },
                )
                response.raise_for_status()
                async with lock:
                    latencies.append(time.perf_counter() - started)

        await asyncio.gather(*(one(index) for index in range(requests)))

    return summarize(latencies, 1.0)


async def timed_load(
    url: str,
    api_key: str,
    model: str,
    requests: int,
    concurrency: int,
    warmup: int,
) -> dict[str, float]:
    await load(url, api_key, model, min(warmup, requests), concurrency)
    started = time.perf_counter()
    result = await load(url, api_key, model, requests, concurrency)
    result["rps"] = requests / (time.perf_counter() - started)
    return result


def print_table(rows: list[tuple[str, dict[str, float]]], markdown: bool) -> None:
    if markdown:
        print("| Path | p50 | p95 | mean | req/s |")
        print("| --- | ---: | ---: | ---: | ---: |")
        for name, row in rows:
            print(
                f"| {name} | {row['p50_ms']:.1f} ms | {row['p95_ms']:.1f} ms "
                f"| {row['mean_ms']:.1f} ms | {row['rps']:.1f} |"
            )
        return
    for name, row in rows:
        print(
            f"{name:<12} p50={row['p50_ms']:.1f}ms p95={row['p95_ms']:.1f}ms "
            f"mean={row['mean_ms']:.1f}ms {row['rps']:.1f} req/s"
        )


async def run(args: argparse.Namespace) -> None:
    if args.url:
        proxy_url = args.url
        direct_url = args.direct_url
        proxy_key = args.api_key
        direct_key = args.direct_api_key
        rows = [
            (
                "proxy",
                await timed_load(
                    proxy_url,
                    proxy_key,
                    args.model,
                    args.requests,
                    args.concurrency,
                    args.warmup,
                ),
            )
        ]
        if direct_url:
            rows.insert(
                0,
                (
                    "upstream",
                    await timed_load(
                        direct_url,
                        direct_key,
                        args.model,
                        args.requests,
                        args.concurrency,
                        args.warmup,
                    ),
                ),
            )
    else:
        with tempfile.TemporaryDirectory() as tmp:
            with ProxyHarness(Path(tmp)) as harness:
                rows = [
                    (
                        "upstream",
                        await timed_load(
                            harness.fake_url,
                            "demo-upstream",
                            args.model,
                            args.requests,
                            args.concurrency,
                            args.warmup,
                        ),
                    ),
                    (
                        "proxy",
                        await timed_load(
                            harness.proxy_url,
                            MASTER_KEY,
                            args.model,
                            args.requests,
                            args.concurrency,
                            args.warmup,
                        ),
                    ),
                ]

    print_table(rows, args.markdown)
    if not args.url:
        print("\nLocal demo upstream; excludes real Gemini/network latency and pricing.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="proxy URL; omit to start the local demo")
    parser.add_argument("--api-key", default=MASTER_KEY)
    parser.add_argument("--direct-url", help="optional upstream URL for baseline")
    parser.add_argument("--direct-api-key", default="demo-upstream")
    parser.add_argument("--model", default=ALIAS)
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--warmup", type=int, default=5)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    if args.requests < 1 or args.concurrency < 1:
        parser.error("--requests and --concurrency must be positive")
    asyncio.run(run(args))
    return 0


if __name__ == "__main__":
    sys.exit(main())
