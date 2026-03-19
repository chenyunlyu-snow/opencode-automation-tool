import json
from pathlib import Path

from opencode_runner.models import GlobalConfig, TaskSpec


def discover_task_files(tasks_dir: Path) -> list[Path]:
    if not tasks_dir.exists():
        return []
    return sorted(path for path in tasks_dir.glob("*.md") if path.is_file())


def _load_sidecar(task_path: Path) -> dict:
    sidecar_path = task_path.with_suffix(".task.json")
    if not sidecar_path.exists():
        return {}
    return json.loads(sidecar_path.read_text(encoding="utf-8"))


def load_task_spec(task_path: Path, config: GlobalConfig) -> TaskSpec:
    metadata = _load_sidecar(task_path)
    return TaskSpec(
        task_id=task_path.stem,
        description_path=task_path,
        description_text=task_path.read_text(encoding="utf-8"),
        template=metadata.get("template"),
        cwd=metadata.get("cwd"),
        isolation=metadata.get("isolation"),
        repeat=int(metadata.get("repeat", 1)),
        retry_on_failure=metadata.get("retry_on_failure"),
        enabled=bool(metadata.get("enabled", True)),
        tags=list(metadata.get("tags", [])),
    )


def load_enabled_tasks(config: GlobalConfig) -> list[TaskSpec]:
    task_specs = [
        load_task_spec(task_path, config)
        for task_path in discover_task_files(Path(config.tasks_dir))
    ]
    return [task for task in task_specs if task.enabled]
