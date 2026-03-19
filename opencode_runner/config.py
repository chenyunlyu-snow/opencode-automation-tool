import json
import shlex
from pathlib import Path

from opencode_runner.models import GlobalConfig


REQUIRED_KEYS = {
    "opencode_command",
    "default_template",
    "default_isolation",
    "tasks_dir",
    "templates_dir",
    "runs_dir",
}


def parse_command(value: str | list[str]) -> list[str]:
    if isinstance(value, list):
        if not value or not all(isinstance(item, str) and item for item in value):
            raise ValueError("opencode_command list must contain non-empty strings")
        return value
    if isinstance(value, str) and value.strip():
        return shlex.split(value)
    raise ValueError("opencode_command must be a non-empty string or list")


def validate_config(raw: dict) -> None:
    missing = sorted(REQUIRED_KEYS - set(raw))
    if missing:
        raise ValueError(f"Missing required config keys: {', '.join(missing)}")


def load_config(path: Path) -> GlobalConfig:
    raw = json.loads(path.read_text(encoding="utf-8"))
    validate_config(raw)
    base_dir = path.parent
    return GlobalConfig(
        opencode_command=parse_command(raw["opencode_command"]),
        default_template=str(raw["default_template"]),
        default_isolation=str(raw["default_isolation"]),
        default_cwd=str((base_dir / raw.get("default_cwd", ".")).resolve()),
        default_retry_on_failure=int(raw.get("default_retry_on_failure", 0)),
        stream_console=bool(raw.get("stream_console", True)),
        stream_file=bool(raw.get("stream_file", True)),
        tasks_dir=str((base_dir / raw["tasks_dir"]).resolve()),
        templates_dir=str((base_dir / raw["templates_dir"]).resolve()),
        runs_dir=str((base_dir / raw["runs_dir"]).resolve()),
    )
