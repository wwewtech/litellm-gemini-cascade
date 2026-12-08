from __future__ import annotations

import pytest

from .harness import ProxyHarness

pytestmark = pytest.mark.integration


def _metric_names(body: str) -> set[str]:
    names = set()
    for line in body.splitlines():
        if not line or line.startswith("#"):
            continue
        names.add(line.split("{", 1)[0].split(" ", 1)[0])
    return names


def test_metrics_require_auth(tmp_path):
    with ProxyHarness(tmp_path, enable_metrics=True) as harness:
        assert harness.scrape_metrics(auth=None).status_code == 401
        assert harness.scrape_metrics(auth="wrong-key").status_code == 401

        authorized = harness.scrape_metrics()
        assert authorized.status_code == 200
        assert authorized.headers["content-type"].startswith("text/plain")


def test_metrics_track_cascade_traffic(tmp_path):
    with ProxyHarness(tmp_path, enable_metrics=True) as harness:
        harness.control(fail={"tier-1": 429})
        assert harness.chat("fallback request").status_code == 200
        assert harness.chat("cache this prompt").status_code == 200
        assert harness.chat("cache this prompt").status_code == 200

        harness.control(fail={f"tier-{order}": 429 for order in range(1, 5)})
        assert harness.chat("all tiers fail").status_code == 429

        body = harness.scrape_metrics().text
        names = _metric_names(body)

        assert "litellm_proxy_total_requests_metric_total" in names
        assert "litellm_proxy_failed_requests_metric_total" in names
        assert "litellm_deployment_successful_fallbacks_total" in names
        assert "litellm_deployment_cooled_down_total" in names
        assert "litellm_request_total_latency_metric_bucket" in names
        assert "litellm_cache_hits_metric_total" in names
        assert 'status_code="200"' in body
        assert 'exception_status="429"' in body


def test_metrics_are_opt_in(tmp_path):
    with ProxyHarness(tmp_path) as harness:
        assert harness.scrape_metrics().status_code == 404
