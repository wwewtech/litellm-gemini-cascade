"""Start the real LiteLLM proxy against the deterministic demo upstream."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx
import yaml

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "demo"
ALIAS = "gemini-free-cascade"
MASTER_KEY = "sk-integration"
FAKE_KEY = "demo-upstream"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _tail(path: Path, lines: int = 40) -> str:
    if not path.exists():
        return ""
    content = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return "\n".join(content[-lines:])


class ProxyHarness:
    def __init__(
        self,
        workdir: Path,
        cooldown: int = 60,
        *,
        enable_metrics: bool = False,
    ) -> None:
        self.workdir = Path(workdir)
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.cooldown = cooldown
        self.enable_metrics = enable_metrics
        self.fake_port = free_port()
        self.proxy_port = free_port()
        self.fake_url = f"http://127.0.0.1:{self.fake_port}"
        self.proxy_url = f"http://127.0.0.1:{self.proxy_port}"
        self.fake_log = self.workdir / "fake-upstream.log"
        self.proxy_log = self.workdir / "litellm-proxy.log"
        self._fake_log_handle = None
        self._proxy_log_handle = None
        self._fake = None
        self._proxy = None
        self.client = httpx.Client(timeout=30, trust_env=False)

    def __enter__(self) -> ProxyHarness:
        try:
            self.write_config()
            self.start_fake()
            self.start_proxy()
            self.wait_ready()
        except Exception:
            self.__exit__(*sys.exc_info())
            raise
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.client.close()
        for process, handle in (
            (self._proxy, self._proxy_log_handle),
            (self._fake, self._fake_log_handle),
        ):
            self._stop(process)
            if handle is not None:
                handle.close()

    @staticmethod
    def _stop(process: subprocess.Popen | None) -> None:
        if process is None or process.poll() is not None:
            return
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        else:
            process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)

    def write_config(self) -> None:
        model_list = []
        for order in range(1, 5):
            model_list.append(
                {
                    "model_name": ALIAS,
                    "litellm_params": {
                        "model": f"openai/tier-{order}",
                        "api_base": f"{self.fake_url}/v1",
                        "api_key": FAKE_KEY,
                        "rpm": 1000,
                        "tpm": 1_000_000,
                        "rpd": 10_000,
                        "timeout": 10,
                        "cooldown_time": self.cooldown,
                        "order": order,
                    },
                }
            )

        litellm_settings: dict[str, Any] = {
            "cache": True,
            "cache_params": {"type": "local", "ttl": 60},
            "request_timeout": 10,
        }
        if self.enable_metrics:
            litellm_settings.update(
                {
                    "callbacks": ["prometheus"],
                    "require_auth_for_metrics_endpoint": True,
                }
            )

        config = {
            "model_list": model_list,
            "router_settings": {
                "routing_strategy": "simple-shuffle",
                "num_retries": 0,
                "max_fallbacks": 4,
                "allowed_fails": 0,
                "cooldown_time": self.cooldown,
                "retry_policy": {
                    "RateLimitErrorRetries": 0,
                    "TimeoutErrorRetries": 0,
                    "InternalServerErrorRetries": 0,
                    "ServiceUnavailableErrorRetries": 0,
                },
                "enable_pre_call_checks": True,
            },
            "litellm_settings": litellm_settings,
            "general_settings": {"master_key": MASTER_KEY},
        }
        (self.workdir / "config.yaml").write_text(
            yaml.safe_dump(config, sort_keys=False), encoding="utf-8"
        )

    def start_fake(self) -> None:
        self._fake_log_handle = self.fake_log.open("wb")
        self._fake = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "fake_gemini:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(self.fake_port),
            ],
            cwd=DEMO,
            env=self._env(),
            stdout=self._fake_log_handle,
            stderr=subprocess.STDOUT,
        )

    def start_proxy(self) -> None:
        executable = shutil.which("litellm")
        if not executable:
            candidate = Path(sys.executable).with_name(
                "litellm.exe" if os.name == "nt" else "litellm"
            )
            if candidate.exists():
                executable = str(candidate)
        if not executable:
            raise RuntimeError("litellm executable not found; install requirements.txt")
        self._proxy_log_handle = self.proxy_log.open("wb")
        self._proxy = subprocess.Popen(
            [
                executable,
                "--config",
                str(self.workdir / "config.yaml"),
                "--host",
                "127.0.0.1",
                "--port",
                str(self.proxy_port),
            ],
            cwd=self.workdir,
            env=self._env(),
            stdout=self._proxy_log_handle,
            stderr=subprocess.STDOUT,
        )

    def _env(self) -> dict[str, str]:
        env = os.environ.copy()
        env.update(
            {
                "PYTHONUTF8": "1",
                "PYTHONIOENCODING": "utf-8",
                "LITELLM_LOCAL_MODEL_COST_MAP": "True",
                "LITELLM_LOG": "ERROR",
            }
        )
        return env

    def wait_ready(self) -> None:
        self._wait_url(self.fake_url + "/health", self._fake, self.fake_log)
        self._wait_url(
            self.proxy_url + "/health/liveliness", self._proxy, self.proxy_log, timeout=90
        )

    def _wait_url(
        self,
        url: str,
        process: subprocess.Popen | None,
        log: Path,
        timeout: int = 30,
    ) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if process is not None and process.poll() is not None:
                raise RuntimeError(
                    f"process exited before {url} was ready\n{_tail(log)}"
                )
            try:
                if self.client.get(url, timeout=2).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.5)
        raise RuntimeError(f"timed out waiting for {url}\n{_tail(log)}")

    def control(self, fail: dict[str, int] | None = None, delay_ms: int = 0) -> None:
        response = self.client.post(
            self.fake_url + "/control",
            json={"fail": fail or {}, "delay_ms": delay_ms},
        )
        response.raise_for_status()

    def hits(self) -> dict[str, int]:
        response = self.client.get(self.fake_url + "/hits")
        response.raise_for_status()
        return response.json()["hits"]

    def chat(
        self,
        content: str,
        *,
        stream: bool = False,
        auth: str | None = MASTER_KEY,
    ) -> httpx.Response:
        headers = {"Authorization": f"Bearer {auth}"} if auth is not None else {}
        payload: dict[str, Any] = {
            "model": ALIAS,
            "messages": [{"role": "user", "content": content}],
        }
        if stream:
            payload["stream"] = True
        return self.client.post(
            self.proxy_url + "/v1/chat/completions",
            headers=headers,
            json=payload,
        )

    def models(self) -> httpx.Response:
        return self.client.get(
            self.proxy_url + "/v1/models",
            headers={"Authorization": f"Bearer {MASTER_KEY}"},
        )

    def health(self) -> httpx.Response:
        return self.client.get(self.proxy_url + "/health/liveliness")

    def scrape_metrics(self, auth: str | None = MASTER_KEY) -> httpx.Response:
        headers = {"Authorization": f"Bearer {auth}"} if auth is not None else {}
        return self.client.get(
            self.proxy_url + "/metrics/", headers=headers, follow_redirects=True
        )
