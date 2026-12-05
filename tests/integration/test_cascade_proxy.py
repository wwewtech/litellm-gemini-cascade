from __future__ import annotations

import json

import pytest

from .harness import ALIAS, MASTER_KEY, ProxyHarness

pytestmark = pytest.mark.integration


def _content(response) -> str:
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


def test_openai_contract_auth_cache_and_cascade(tmp_path):
    with ProxyHarness(tmp_path) as harness:
        assert harness.health().status_code == 200

        models = harness.models()
        assert models.status_code == 200
        assert [item["id"] for item in models.json()["data"]] == [ALIAS]

        unauthorized = harness.chat("hello", auth="wrong-key")
        assert unauthorized.status_code in (400, 401)

        harness.control(fail={})
        first = harness.chat("normal request")
        assert first.status_code == 200
        assert _content(first) == "served by tier-1"
        assert harness.hits() == {"tier-1": 1}

        harness.control(fail={"tier-1": 429})
        fallback = harness.chat("fallback request")
        assert fallback.status_code == 200
        assert _content(fallback) == "served by tier-2"
        assert harness.hits() == {"tier-1": 1, "tier-2": 1}

        cooled_down = harness.chat("cooldown request")
        assert cooled_down.status_code == 200
        assert _content(cooled_down) == "served by tier-2"
        assert harness.hits() == {"tier-1": 1, "tier-2": 2}

        cached_first = harness.chat("cache this prompt")
        cached_second = harness.chat("cache this prompt")
        assert _content(cached_first) == _content(cached_second) == "served by tier-2"
        assert harness.hits() == {"tier-1": 1, "tier-2": 3}

        with harness.client.stream(
            "POST",
            harness.proxy_url + "/v1/chat/completions",
            headers={"Authorization": f"Bearer {MASTER_KEY}"},
            json={
                "model": ALIAS,
                "messages": [{"role": "user", "content": "stream this"}],
                "stream": True,
            },
        ) as stream:
            assert stream.status_code == 200
            assert stream.headers["content-type"].startswith("text/event-stream")
            body = b"".join(stream.iter_bytes()).decode()

        chunks = [
            json.loads(line.removeprefix("data: "))
            for line in body.splitlines()
            if line.startswith("data: {")
        ]
        text = "".join(
            chunk["choices"][0]["delta"].get("content", "") for chunk in chunks
        )
        assert "served by tier-2" in text


def test_5xx_falls_back_without_retrying_same_tier(tmp_path):
    with ProxyHarness(tmp_path) as harness:
        harness.control(fail={"tier-1": 500})
        response = harness.chat("upstream failure")
        assert response.status_code == 200
        assert _content(response) == "served by tier-2"
        assert harness.hits() == {"tier-1": 1, "tier-2": 1}
