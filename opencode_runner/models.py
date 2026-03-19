from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class GlobalConfig:
    opencode_command: list[str]
    default_template: str
    default_isolation: str
    default_cwd: str
    default_retry_on_failure: int
    stream_console: bool
    stream_file: bool
    tasks_dir: str
    templates_dir: str
    runs_dir: str


@dataclass
class TaskSpec:
    task_id: str
    description_path: Path
    description_text: str
    template: str | None
    cwd: str | None
    isolation: str | None
    repeat: int
    retry_on_failure: int | None
    enabled: bool
    tags: list[str]


@dataclass
class PlannedRun:
    task_id: str
    run_index: int
    attempt_index: int
    run_id: str
    prompt_text: str
    cwd: Path
    isolation_mode: str
    template_used: str
    execution_id: str = ""
    execution_dir: Path | None = None


@dataclass
class CompletedRun:
    status: str
    exit_code: int
    started_at: str
    finished_at: str
    stdout: str
    stderr: str


@dataclass
class ResolvedWorkspace:
    cwd: Path
    requested_mode: str
    actual_mode: str


RunRecord = dict[str, Any]
