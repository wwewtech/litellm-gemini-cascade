"""Deterministic OpenAI-compatible upstream for the demo and integration tests.

It is intentionally small: no real model calls, no external network, and no
credentials. The proxy talks to it exactly as it would talk to an OpenAI-
compatible provider, which makes cascade/fallback behavior reproducible.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

app = FastAPI(title="LiteLLM Gemini Cascade demo upstream")

state: dict[str, Any] = {
    "fail": {},
    "hits": Counter(),
    "delay_ms": 0,
}


def reset(fail: dict[str, int] | None = None, delay_ms: int = 0) -> None:
    state["fail"] = {str(k): int(v) for k, v in (fail or {}).items()}
    state["delay_ms"] = max(0, int(delay_ms))
    state["hits"] = Counter()


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "demo-upstream", "docs": "/docs"}


@app.get("/health")
def health() -> dict[str, bool]:
    return {"ok": True}


@app.get("/hits")
def hits() -> dict[str, Any]:
    return {
        "fail": state["fail"],
        "hits": dict(state["hits"]),
        "delay_ms": state["delay_ms"],
    }


@app.post("/control")
async def control(request: Request) -> dict[str, Any]:
    body = await request.json()
    reset(body.get("fail"), body.get("delay_ms", 0))
    return {"ok": True, **hits()}


@app.get("/v1/models")
def models() -> dict[str, Any]:
    return {
        "object": "list",
        "data": [
            {"id": f"tier-{index}", "object": "model", "owned_by": "demo"}
            for index in range(1, 5)
        ],
    }


def _error(model: str, status: int) -> JSONResponse:
    kinds = {
        429: ("rate_limit_error", "quota exhausted"),
        500: ("server_error", "upstream failed"),
        503: ("service_unavailable", "upstream unavailable"),
    }
    kind, message = kinds.get(status, ("upstream_error", "upstream error"))
    return JSONResponse(
        status_code=status,
        headers={"Retry-After": "1"},
        content={
            "error": {
                "message": f"{message} for {model}",
                "type": kind,
                "code": status,
            }
        },
    )


def _chunk(model: str, content: str = "", finish_reason: str | None = None) -> dict[str, Any]:
    return {
        "id": "chatcmpl-demo",
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "delta": {"content": content} if content else {},
                "finish_reason": finish_reason,
            }
        ],
    }


@app.post("/v1/chat/completions")
async def chat(request: Request):
    body = await request.json()
    model = str(body.get("model", ""))
    state["hits"][model] += 1

    if state["delay_ms"]:
        import asyncio

        await asyncio.sleep(state["delay_ms"] / 1000)

    status = state["fail"].get(model)
    if status:
        return _error(model, int(status))

    content = f"served by {model}"

    if body.get("stream"):
        def generate():
            for part in ("served ", "by ", model):
                yield f"data: {json.dumps(_chunk(model, part))}\n\n"
            yield f"data: {json.dumps(_chunk(model, finish_reason='stop'))}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(generate(), media_type="text/event-stream")

    return {
        "id": "chatcmpl-demo",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 5, "completion_tokens": 4, "total_tokens": 9},
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8080)
