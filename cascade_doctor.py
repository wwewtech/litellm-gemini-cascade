#!/usr/bin/env python3
"""Validate a cascade config and, optionally, a running proxy.

The doctor is intentionally read-only and prints environment variable names,
never values. It is useful before starting the proxy, after editing tiers, and
when a client gets an unexpected 401/404.

    python cascade_doctor.py
    python cascade_doctor.py --offline
    python cascade_doctor.py --json
    python cascade_doctor.py --base-url http://127.0.0.1:4000
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

ENV_REF = "os.environ/"
ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
PLACEHOLDER_PREFIXES = ("PASTE_", "YOUR_", "CHANGEME")


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checks: list[dict[str, str]] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)

    def ok(self, message: str) -> None:
        self.checks.append({"level": "ok", "message": message})

    def warn(self, message: str) -> None:
        self.warnings.append(message)
        self.checks.append({"level": "warn", "message": message})

    def fail(self, message: str) -> None:
        self.errors.append(message)
        self.checks.append({"level": "error", "message": message})


def parse_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        if not ENV_NAME_RE.match(name):
            continue
        value = value.strip().strip('"').strip("'")
        values[name] = value
    return values


def env_value(name: str, file_env: dict[str, str]) -> str | None:
    value = os.environ.get(name, file_env.get(name))
    if value is None:
        return None
    value = value.strip()
    if not value or value.startswith(PLACEHOLDER_PREFIXES):
        return None
    return value


def env_ref(value: Any) -> str | None:
    if isinstance(value, str) and value.startswith(ENV_REF):
        return value[len(ENV_REF):]
    return None


def check_config(config_path: Path, env_path: Path) -> Report:
    report = Report()
    if not config_path.exists():
        report.fail(f"config not found: {config_path}")
        return report
    if not env_path.exists():
        report.fail(f"env file not found: {env_path}")
    file_env = parse_env(env_path)

    try:
        data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        report.fail(f"cannot parse {config_path}: {exc}")
        return report

    if not isinstance(data, dict):
        report.fail("config root must be a mapping")
        return report

    models = data.get("model_list")
    if not isinstance(models, list) or not models:
        report.fail("model_list is empty")
        return report

    aliases: set[str] = set()
    orders: list[int] = []
    required_env: set[str] = set()
    for index, deployment in enumerate(models, start=1):
        if not isinstance(deployment, dict):
            report.fail(f"model_list[{index}] is not a mapping")
            continue
        alias = deployment.get("model_name")
        params = deployment.get("litellm_params")
        if not isinstance(alias, str) or not alias:
            report.fail(f"model_list[{index}] has no model_name")
            continue
        aliases.add(alias)
        if not isinstance(params, dict):
            report.fail(f"{alias} has no litellm_params")
            continue
        if not isinstance(params.get("model"), str) or not params["model"]:
            report.fail(f"{alias} has no litellm_params.model")
        key_ref = env_ref(params.get("api_key"))
        if key_ref:
            required_env.add(key_ref)
        else:
            report.warn(f"{alias} does not reference api_key via {ENV_REF}")
        order = params.get("order")
        if isinstance(order, int) and not isinstance(order, bool) and order > 0:
            orders.append(order)
        else:
            report.fail(f"{alias} has invalid order: {order!r}")

    if len(aliases) != 1:
        report.warn(f"multiple model aliases found: {', '.join(sorted(aliases))}")
    else:
        report.ok(f"alias {next(iter(aliases))} has {len(models)} deployment(s)")

    if orders and len(set(orders)) < 2:
        report.warn("all deployments use the same order; no cascade fallback levels")
    if sorted(set(orders)) != list(range(1, len(set(orders)) + 1)):
        report.warn(f"orders are not contiguous from 1: {sorted(set(orders))}")
    else:
        report.ok(f"tier orders: {sorted(set(orders))}")

    general = data.get("general_settings") or {}
    master_ref = env_ref(general.get("master_key")) if isinstance(general, dict) else None
    if master_ref:
        required_env.add(master_ref)
    else:
        report.warn(f"general_settings.master_key does not use {ENV_REF}")

    for name in sorted(required_env):
        if env_value(name, file_env) is None:
            report.fail(f"missing or placeholder environment variable: {name}")
        else:
            report.ok(f"environment variable set: {name}")

    settings = data.get("litellm_settings") or {}
    if isinstance(settings, dict) and settings.get("cache") is True:
        cache = settings.get("cache_params") or {}
        cache_type = cache.get("type", "local") if isinstance(cache, dict) else "local"
        ttl = cache.get("ttl", "?") if isinstance(cache, dict) else "?"
        report.ok(f"cache enabled: {cache_type}, ttl={ttl}s")
    else:
        report.warn("litellm_settings.cache is not enabled")

    router = data.get("router_settings") or {}
    if isinstance(router, dict):
        if router.get("enable_pre_call_checks"):
            report.ok("pre-call quota checks enabled")
        else:
            report.warn("router_settings.enable_pre_call_checks is not enabled")
        report.summary["max_fallbacks"] = router.get("max_fallbacks")

    report.summary.update(
        {
            "config": str(config_path),
            "env": str(env_path),
            "alias": sorted(aliases),
            "deployments": len(models),
            "tiers": sorted(set(orders)),
            "required_env": sorted(required_env),
        }
    )
    return report


def check_http(
    base_url: str,
    api_key: str | None,
    timeout: float,
) -> tuple[bool, str, list[str]]:
    url = base_url.rstrip("/")
    try:
        with urllib.request.urlopen(url + "/health/liveliness", timeout=timeout) as response:
            health_status = response.status
    except urllib.error.HTTPError as exc:
        return False, f"health endpoint returned HTTP {exc.code}", []
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return False, f"proxy is not reachable at {url}: {exc}", []

    request = urllib.request.Request(url + "/v1/models")
    if api_key:
        request.add_header("Authorization", f"Bearer {api_key}")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return False, f"/v1/models returned HTTP {exc.code}", []
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return False, f"cannot read /v1/models: {exc}", []

    models = [item.get("id") for item in payload.get("data", []) if isinstance(item, dict)]
    return True, f"proxy healthy (health={health_status})", [str(model) for model in models]


def run(
    config_path: Path,
    env_path: Path,
    base_url: str,
    api_key: str | None,
    timeout: float,
    offline: bool,
) -> Report:
    report = check_config(config_path, env_path)
    if report.errors or offline:
        return report

    file_env = parse_env(env_path)
    master_ref = None
    try:
        data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
        general = data.get("general_settings") or {}
        if isinstance(general, dict):
            master_ref = env_ref(general.get("master_key"))
    except (OSError, yaml.YAMLError):
        pass
    key = api_key or (env_value(master_ref, file_env) if master_ref else None)

    healthy, message, models = check_http(base_url, key, timeout)
    if not healthy:
        report.warn(message + " (start the proxy, or use --offline)")
        return report

    report.ok(message)
    expected = report.summary.get("alias", [])
    if expected and models and not set(expected).intersection(models):
        report.fail(f"/v1/models does not expose {', '.join(expected)}")
    else:
        report.ok(f"/v1/models exposes: {', '.join(models) or 'none'}")
    return report


def print_report(report: Report, as_json: bool) -> None:
    if as_json:
        print(
            json.dumps(
                {
                    "ok": not report.errors,
                    "errors": report.errors,
                    "warnings": report.warnings,
                    "checks": report.checks,
                    "summary": report.summary,
                },
                indent=2,
            )
        )
        return

    print("LiteLLM Gemini Cascade doctor")
    for check in report.checks:
        label = {"ok": "ok", "warn": "warn", "error": "error"}[check["level"]]
        print(f"[{label:5}] {check['message']}")
    if report.errors:
        print(f"\n{len(report.errors)} error(s); fix them before starting the proxy.")
    elif report.warnings:
        print(f"\nConfig is usable with {len(report.warnings)} warning(s).")
    else:
        print("\nConfig looks good.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    parser.add_argument("--env", type=Path, default=Path(".env"))
    parser.add_argument("--base-url", default="http://127.0.0.1:4000")
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--offline", action="store_true", help="skip HTTP checks")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    report = run(
        args.config,
        args.env,
        args.base_url,
        args.api_key,
        args.timeout,
        args.offline,
    )
    print_report(report, args.as_json)
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
