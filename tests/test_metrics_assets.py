from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DASHBOARD = ROOT / "dashboards" / "litellm-gemini-cascade.json"


class DashboardTests(unittest.TestCase):
    def test_dashboard_is_valid_json(self) -> None:
        data = json.loads(DASHBOARD.read_text(encoding="utf-8"))
        self.assertEqual(data["uid"], "litellm-gemini-cascade")
        self.assertTrue(data["panels"])

    def test_dashboard_selects_prometheus_datasource(self) -> None:
        data = json.loads(DASHBOARD.read_text(encoding="utf-8"))
        variables = {item["name"]: item for item in data["templating"]["list"]}
        self.assertEqual(variables["DS_PROMETHEUS"]["type"], "datasource")

        for panel in data["panels"]:
            self.assertEqual(
                panel["datasource"]["uid"], "${DS_PROMETHEUS}", panel["title"]
            )
            for target in panel.get("targets", []):
                self.assertTrue(target["expr"], panel["title"])

    def test_dashboard_uses_exported_metric_names(self) -> None:
        data = json.loads(DASHBOARD.read_text(encoding="utf-8"))
        expressions = "\n".join(
            target["expr"]
            for panel in data["panels"]
            for target in panel.get("targets", [])
        )

        self.assertIn("litellm_proxy_total_requests_metric_total", expressions)
        self.assertIn("litellm_proxy_failed_requests_metric_total", expressions)
        self.assertIn("litellm_deployment_successful_fallbacks_total", expressions)
        self.assertIn("litellm_deployment_cooled_down_total", expressions)
        self.assertIn("litellm_request_total_latency_metric_bucket", expressions)
        self.assertIn("litellm_cache_hits_metric_total", expressions)
        self.assertIn("litellm_deployment_state", expressions)
