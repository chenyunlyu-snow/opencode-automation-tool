import json
import shutil
import unittest
from pathlib import Path
from uuid import uuid4

from opencode_runner.config import load_config, parse_command, validate_config
from opencode_runner.models import GlobalConfig, PlannedRun, TaskSpec


TEST_TMP_ROOT = Path(__file__).resolve().parents[1] / ".tmp-tests"
TEST_TMP_ROOT.mkdir(exist_ok=True)


class TempDirTestCase(unittest.TestCase):
    def make_temp_dir(self) -> Path:
        path = TEST_TMP_ROOT / uuid4().hex
        path.mkdir(parents=True, exist_ok=False)
        self.addCleanup(lambda: shutil.rmtree(path, ignore_errors=True))
        return path


class ConfigTests(TempDirTestCase):
    def test_models_import(self):
        self.assertTrue(GlobalConfig)
        self.assertTrue(TaskSpec)
        self.assertTrue(PlannedRun)

    def test_parse_opencode_command_accepts_single_binary(self):
        self.assertEqual(parse_command("opencode-cli"), ["opencode-cli"])

    def test_parse_opencode_command_accepts_command_prefix(self):
        self.assertEqual(parse_command("py -c"), ["py", "-c"])

    def test_validate_config_rejects_missing_required_keys(self):
        with self.assertRaises(ValueError):
            validate_config({"opencode_command": "opencode"})

    def test_load_config_reads_defaults(self):
        root = self.make_temp_dir()
        config_path = root / "config.json"
        config_path.write_text(
            json.dumps(
                {
                    "opencode_command": "opencode",
                    "default_template": "default_prompt.txt",
                    "default_isolation": "shared",
                    "default_cwd": ".",
                    "default_retry_on_failure": 0,
                    "stream_console": True,
                    "stream_file": True,
                    "tasks_dir": "tasks",
                    "templates_dir": "templates",
                    "runs_dir": "runs"
                }
            ),
            encoding="utf-8",
        )
        config = load_config(config_path)
        self.assertEqual(config.opencode_command, ["opencode"])
        self.assertTrue(config.tasks_dir.endswith("tasks"))

    def test_load_config_reads_streaming_defaults(self):
        root = self.make_temp_dir()
        config_path = root / "config.json"
        config_path.write_text(
            json.dumps(
                {
                    "opencode_command": "opencode",
                    "default_template": "default_prompt.txt",
                    "default_isolation": "shared",
                    "default_cwd": ".",
                    "default_retry_on_failure": 0,
                    "stream_console": False,
                    "stream_file": True,
                    "tasks_dir": "tasks",
                    "templates_dir": "templates",
                    "runs_dir": "runs"
                }
            ),
            encoding="utf-8",
        )
        config = load_config(config_path)
        self.assertFalse(config.stream_console)
        self.assertTrue(config.stream_file)

    def test_load_config_accepts_explicit_command_path(self):
        root = self.make_temp_dir()
        config_path = root / "config.json"
        config_path.write_text(
            json.dumps(
                {
                    "opencode_command": "C:/tools/opencode.cmd",
                    "default_template": "default_prompt.txt",
                    "default_isolation": "shared",
                    "default_cwd": ".",
                    "default_retry_on_failure": 0,
                    "stream_console": True,
                    "stream_file": False,
                    "tasks_dir": "tasks",
                    "templates_dir": "templates",
                    "runs_dir": "runs"
                }
            ),
            encoding="utf-8",
        )
        config = load_config(config_path)
        self.assertEqual(config.opencode_command, ["C:/tools/opencode.cmd"])
        self.assertTrue(config.stream_console)
        self.assertFalse(config.stream_file)


if __name__ == "__main__":
    unittest.main()
