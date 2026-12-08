from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import generate_config


class KeysFromEnvTests(unittest.TestCase):
    def _write_env(self, text: str) -> Path:
        with tempfile.NamedTemporaryFile(
            "w", delete=False, suffix=".env", encoding="utf-8"
        ) as tmp:
            tmp.write(text)
            path = Path(tmp.name)
        self.addCleanup(path.unlink, missing_ok=True)
        return path

    def _write_env_bytes(self, data: bytes) -> Path:
        with tempfile.NamedTemporaryFile("wb", delete=False, suffix=".env") as tmp:
            tmp.write(data)
            path = Path(tmp.name)
        self.addCleanup(path.unlink, missing_ok=True)
        return path

    def test_reads_contiguous_keys(self) -> None:
        env = self._write_env(
            "GEMINI_API_KEY_1=AQ.one\n"
            "GEMINI_API_KEY_2=AQ.two\n"
        )
        self.assertEqual(generate_config.keys_from_env(env), [1, 2])

    def test_reads_export_prefix_and_quotes(self) -> None:
        env = self._write_env(
            'export GEMINI_API_KEY_1="AQ.one"\n'
            "GEMINI_API_KEY_2='AQ.two'\n"
        )
        self.assertEqual(generate_config.keys_from_env(env), [1, 2])

    def test_reads_utf8_bom(self) -> None:
        env = self._write_env_bytes(
            b"\xef\xbb\xbfGEMINI_API_KEY_1=AQ.one\n"
        )
        self.assertEqual(generate_config.keys_from_env(env), [1])

    def test_ignores_comments_and_placeholders(self) -> None:
        env = self._write_env(
            "# GEMINI_API_KEY_2=AQ.two\n"
            "GEMINI_API_KEY_1=PASTE_GEMINI_API_KEY_1\n"
        )
        with self.assertRaises(SystemExit):
            generate_config.keys_from_env(env)

    def test_rejects_gaps(self) -> None:
        env = self._write_env(
            "GEMINI_API_KEY_1=AQ.one\n"
            "GEMINI_API_KEY_3=AQ.three\n"
        )
        with self.assertRaises(SystemExit):
            generate_config.keys_from_env(env)

    def test_rejects_key_zero(self) -> None:
        env = self._write_env("GEMINI_API_KEY_0=AQ.zero\n")
        with self.assertRaises(SystemExit) as ctx:
            generate_config.keys_from_env(env)
        self.assertIn("GEMINI_API_KEY_1", str(ctx.exception))


class RenderTests(unittest.TestCase):
    def test_single_key_default(self) -> None:
        data = yaml.safe_load(generate_config.render(1))
        self.assertEqual(len(data["model_list"]), 4)
        self.assertEqual(
            [m["litellm_params"]["order"] for m in data["model_list"]],
            [1, 2, 3, 4],
        )
        self.assertTrue(
            all(
                m["litellm_params"]["api_key"] == "os.environ/GEMINI_API_KEY_1"
                for m in data["model_list"]
            )
        )

    def test_multi_key(self) -> None:
        data = yaml.safe_load(generate_config.render(6))
        self.assertEqual(len(data["model_list"]), 24)
        self.assertEqual(
            sorted({m["litellm_params"]["order"] for m in data["model_list"]}),
            [1, 2, 3, 4],
        )
        self.assertEqual(
            sorted({m["litellm_params"]["api_key"] for m in data["model_list"]}),
            [f"os.environ/GEMINI_API_KEY_{i}" for i in range(1, 7)],
        )

    def test_render_has_no_literal_keys(self) -> None:
        text = generate_config.render(2)
        self.assertNotIn("AQ.", text)
        self.assertNotIn("AIza", text)

    def test_metrics_are_opt_in(self) -> None:
        data = yaml.safe_load(generate_config.render(1))
        self.assertNotIn("callbacks", data["litellm_settings"])

    def test_metrics_block(self) -> None:
        data = yaml.safe_load(generate_config.render(2, metrics=True))
        settings = data["litellm_settings"]
        self.assertEqual(settings["callbacks"], ["prometheus"])
        self.assertIs(settings["require_auth_for_metrics_endpoint"], True)
        self.assertEqual(
            settings["prometheus_exclude_labels"],
            list(generate_config.PROMETHEUS_EXCLUDE_LABELS),
        )
        self.assertEqual(len(data["model_list"]), 8)


class CommandLineTests(unittest.TestCase):
    def test_main_writes_explicit_key_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "config.yaml"
            argv = [
                "generate_config.py",
                "--keys",
                "2",
                "--output",
                str(output),
            ]
            with mock.patch.object(sys, "argv", argv):
                self.assertEqual(generate_config.main(), 0)
            data = yaml.safe_load(output.read_text(encoding="utf-8"))
            self.assertEqual(len(data["model_list"]), 8)
            self.assertNotIn("callbacks", data["litellm_settings"])

    def test_main_enables_metrics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "config.yaml"
            argv = [
                "generate_config.py",
                "--keys",
                "1",
                "--metrics",
                "--output",
                str(output),
            ]
            with mock.patch.object(sys, "argv", argv):
                self.assertEqual(generate_config.main(), 0)
            data = yaml.safe_load(output.read_text(encoding="utf-8"))
            self.assertEqual(
                data["litellm_settings"]["callbacks"], ["prometheus"]
            )

    def test_main_reads_keys_from_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = Path(tmp) / ".env"
            env.write_text("GEMINI_API_KEY_1=AQ.one\n", encoding="utf-8")
            output = Path(tmp) / "config.yaml"
            argv = [
                "generate_config.py",
                "--keys",
                "auto",
                "--env",
                str(env),
                "--output",
                str(output),
            ]
            with mock.patch.object(sys, "argv", argv):
                self.assertEqual(generate_config.main(), 0)
            data = yaml.safe_load(output.read_text(encoding="utf-8"))
            self.assertEqual(len(data["model_list"]), 4)

    def test_missing_env_file_exits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                generate_config.keys_from_env(Path(tmp) / "missing.env")


class CheckedInConfigTests(unittest.TestCase):
    def test_default_config_is_single_key(self) -> None:
        data = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
        self.assertEqual(len(data["model_list"]), 4)
        self.assertEqual(
            {m["litellm_params"]["api_key"] for m in data["model_list"]},
            {"os.environ/GEMINI_API_KEY_1"},
        )
        self.assertEqual(data["router_settings"]["max_fallbacks"], 4)
        self.assertEqual(
            data["general_settings"]["master_key"],
            "os.environ/LITELLM_MASTER_KEY",
        )

    def test_default_config_matches_generated_single_key(self) -> None:
        checked_in = yaml.safe_load(
            (ROOT / "config.yaml").read_text(encoding="utf-8")
        )
        generated = yaml.safe_load(generate_config.render(1))
        self.assertEqual(checked_in, generated)

    def test_no_literal_secrets(self) -> None:
        for path in (ROOT / "config.yaml", ROOT / ".env.example"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("AQ.Ab", text)
            self.assertNotIn("AIza", text)


if __name__ == "__main__":
    unittest.main()
