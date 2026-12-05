from __future__ import annotations

import json
from pathlib import Path

import yaml

import cascade_doctor


def write_inputs(tmp_path: Path, *, env: str | None = None, order: int = 1) -> tuple[Path, Path]:
    config = {
        "model_list": [
            {
                "model_name": "gemini-free-cascade",
                "litellm_params": {
                    "model": f"gemini/model-{index}",
                    "api_key": "os.environ/GEMINI_API_KEY_1",
                    "order": order + index - 1,
                },
            }
            for index in range(1, 5)
        ],
        "router_settings": {
            "enable_pre_call_checks": True,
            "max_fallbacks": 4,
        },
        "litellm_settings": {
            "cache": True,
            "cache_params": {"type": "local", "ttl": 3600},
        },
        "general_settings": {"master_key": "os.environ/LITELLM_MASTER_KEY"},
    }
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    env_path = tmp_path / ".env"
    env_path.write_text(
        env
        if env is not None
        else "GEMINI_API_KEY_1=AQ.test\nLITELLM_MASTER_KEY=sk-test\n",
        encoding="utf-8",
    )
    return config_path, env_path


def test_valid_config_is_clean(tmp_path):
    config_path, env_path = write_inputs(tmp_path)
    report = cascade_doctor.check_config(config_path, env_path)
    assert report.errors == []
    assert report.warnings == []
    assert report.summary["deployments"] == 4
    assert report.summary["tiers"] == [1, 2, 3, 4]


def test_missing_environment_variable_is_an_error(tmp_path):
    config_path, env_path = write_inputs(tmp_path, env="LITELLM_MASTER_KEY=sk-test\n")
    report = cascade_doctor.check_config(config_path, env_path)
    assert any("GEMINI_API_KEY_1" in error for error in report.errors)


def test_invalid_order_is_an_error(tmp_path):
    config_path, env_path = write_inputs(tmp_path, order=0)
    report = cascade_doctor.check_config(config_path, env_path)
    assert any("invalid order" in error for error in report.errors)


def test_missing_env_file_is_an_error(tmp_path):
    config_path, _ = write_inputs(tmp_path)
    report = cascade_doctor.check_config(config_path, tmp_path / "missing.env")
    assert any("env file not found" in error for error in report.errors)


def test_env_parser_supports_export_and_quotes(tmp_path):
    env_path = tmp_path / ".env"
    env_path.write_text(
        'export GEMINI_API_KEY_1="AQ.one"\nLITELLM_MASTER_KEY=\'sk-two\'\n',
        encoding="utf-8",
    )
    values = cascade_doctor.parse_env(env_path)
    assert values == {"GEMINI_API_KEY_1": "AQ.one", "LITELLM_MASTER_KEY": "sk-two"}


def test_run_reports_unreachable_proxy_as_warning(tmp_path):
    config_path, env_path = write_inputs(tmp_path)
    report = cascade_doctor.run(
        config_path, env_path, "http://127.0.0.1:1", None, 0.2, offline=False
    )
    assert report.errors == []
    assert any("not reachable" in warning for warning in report.warnings)


def test_run_with_http_success_checks_alias(tmp_path, monkeypatch):
    config_path, env_path = write_inputs(tmp_path)
    monkeypatch.setattr(
        cascade_doctor,
        "check_http",
        lambda *args, **kwargs: (True, "proxy healthy (health=200)", ["gemini-free-cascade"]),
    )
    report = cascade_doctor.run(
        config_path, env_path, "http://127.0.0.1:4000", None, 1, offline=False
    )
    assert report.errors == []
    assert any("/v1/models exposes" in check["message"] for check in report.checks)


def test_json_cli_output(tmp_path, capsys):
    config_path, env_path = write_inputs(tmp_path)
    code = cascade_doctor.main(
        [
            "--config",
            str(config_path),
            "--env",
            str(env_path),
            "--offline",
            "--json",
        ]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["summary"]["tiers"] == [1, 2, 3, 4]

def test_missing_config_is_an_error(tmp_path):
    report = cascade_doctor.check_config(tmp_path / "missing.yaml", tmp_path / ".env")
    assert any("config not found" in error for error in report.errors)


def test_invalid_yaml_is_an_error(tmp_path):
    config_path = tmp_path / "config.yaml"
    config_path.write_text("model_list: [", encoding="utf-8")
    env_path = tmp_path / ".env"
    env_path.write_text("LITELLM_MASTER_KEY=sk-test\n", encoding="utf-8")
    report = cascade_doctor.check_config(config_path, env_path)
    assert any("cannot parse" in error for error in report.errors)


def test_broken_model_entries_are_reported(tmp_path):
    config = {
        "model_list": [
            ["not", "a", "mapping"],
            {"litellm_params": {}},
            {"model_name": "cascade"},
            {"model_name": "cascade", "litellm_params": {}},
            {
                "model_name": "other",
                "litellm_params": {"model": "x", "api_key": "literal", "order": 1},
            },
            {
                "model_name": "other",
                "litellm_params": {"model": "y", "api_key": "literal", "order": 1},
            },
        ],
        "litellm_settings": {"cache": False},
        "router_settings": {},
        "general_settings": {"master_key": "literal"},
    }
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    env_path = tmp_path / ".env"
    env_path.write_text("LITELLM_MASTER_KEY=sk-test\n", encoding="utf-8")
    report = cascade_doctor.check_config(config_path, env_path)
    assert any("not a mapping" in error for error in report.errors)
    assert any("no model_name" in error for error in report.errors)
    assert any("no litellm_params" in error for error in report.errors)
    assert any("no litellm_params.model" in error for error in report.errors)
    assert any("invalid order" in error for error in report.errors)
    assert any("multiple model aliases" in warning for warning in report.warnings)
    assert any("cache is not enabled" in warning for warning in report.warnings)
    assert any("master_key" in warning for warning in report.warnings)


def test_placeholder_environment_variable_is_missing(tmp_path):
    config_path, env_path = write_inputs(
        tmp_path, env="GEMINI_API_KEY_1=PASTE_GEMINI_API_KEY_1\nLITELLM_MASTER_KEY=sk-test\n"
    )
    report = cascade_doctor.check_config(config_path, env_path)
    assert any("GEMINI_API_KEY_1" in error for error in report.errors)


def test_check_http_reads_models(monkeypatch):
    class FakeResponse:
        status = 200

        def __init__(self, payload=None):
            self.payload = payload

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return self.payload

    def fake_urlopen(request, timeout):
        if getattr(request, "full_url", request).endswith("/health/liveliness"):
            return FakeResponse()
        assert request.get_header("Authorization") == "Bearer sk-test"
        return FakeResponse(b'{"data":[{"id":"gemini-free-cascade"}]}')

    monkeypatch.setattr(cascade_doctor.urllib.request, "urlopen", fake_urlopen)
    healthy, message, models = cascade_doctor.check_http(
        "http://127.0.0.1:4000", "sk-test", 1
    )
    assert healthy is True
    assert "proxy healthy" in message
    assert models == ["gemini-free-cascade"]


def test_check_http_reports_http_error(monkeypatch):
    import urllib.error

    def fake_urlopen(request, timeout):
        raise urllib.error.HTTPError(getattr(request, "full_url", request), 401, "unauthorized", {}, None)

    monkeypatch.setattr(cascade_doctor.urllib.request, "urlopen", fake_urlopen)
    healthy, message, models = cascade_doctor.check_http(
        "http://127.0.0.1:4000", None, 1
    )
    assert healthy is False
    assert "HTTP 401" in message
    assert models == []


def test_text_report_prints_errors(tmp_path, capsys):
    report = cascade_doctor.Report()
    report.warn("a warning")
    report.fail("a failure")
    cascade_doctor.print_report(report, as_json=False)
    output = capsys.readouterr().out
    assert "LiteLLM Gemini Cascade doctor" in output
    assert "error(s)" in output
    assert "a warning" in output
