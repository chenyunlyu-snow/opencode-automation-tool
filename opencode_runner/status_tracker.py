import json
from datetime import UTC, datetime
from pathlib import Path

from opencode_runner.models import CompletedRun, PlannedRun, RunRecord, TaskSpec


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def create_execution_id() -> str:
    return datetime.now(UTC).strftime("%Y%m%d-%H%M%S")


def expand_runs(task: TaskSpec, prompt_text: str, cwd: Path, isolation_mode: str, template_used: str) -> list[PlannedRun]:
    runs: list[PlannedRun] = []
    for index in range(1, task.repeat + 1):
        runs.append(
            PlannedRun(
                task_id=task.task_id,
                run_index=index,
                attempt_index=1,
                run_id=f"{task.task_id}-{index}",
                prompt_text=prompt_text,
                cwd=cwd,
                isolation_mode=isolation_mode,
                template_used=template_used,
            )
        )
    return runs


def get_execution_dir(runs_dir: Path, execution_id: str) -> Path:
    return runs_dir / execution_id


def get_task_dir(runs_dir: Path, execution_id: str, task_id: str) -> Path:
    return get_execution_dir(runs_dir, execution_id) / task_id


def get_run_dir(runs_dir: Path, execution_id: str, task_id: str, run_id: str) -> Path:
    return get_task_dir(runs_dir, execution_id, task_id) / run_id


def write_run_log_path(runs_dir: Path, execution_id: str, task_id: str, run_id: str) -> Path:
    run_dir = get_run_dir(runs_dir, execution_id, task_id, run_id)
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir / "output.log"


def create_run_record(
    run: PlannedRun,
    status: str,
    exit_code: int | None,
    started_at: str,
    finished_at: str | None,
    log_path: Path,
) -> RunRecord:
    return {
        "execution_id": run.execution_id,
        "task_id": run.task_id,
        "run_index": run.run_index,
        "attempt_index": run.attempt_index,
        "run_id": run.run_id,
        "status": status,
        "exit_code": exit_code,
        "started_at": started_at,
        "finished_at": finished_at,
        "cwd": str(run.cwd),
        "template_used": run.template_used,
        "isolation_mode": run.isolation_mode,
        "log_path": str(log_path),
    }


def write_run_record(runs_dir: Path, record: RunRecord) -> Path:
    record_path = get_run_dir(
        runs_dir,
        str(record["execution_id"]),
        str(record["task_id"]),
        str(record["run_id"]),
    ) / "record.json"
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record_path


def load_failed_run_ids(runs_dir: Path) -> set[str]:
    if not runs_dir.exists():
        return set()
    failed: set[str] = set()
    for path in runs_dir.glob("*/*/*/record.json"):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("status") == "failed":
            failed.add(str(record.get("run_id")))
    return failed


def apply_completed_run(record: RunRecord, completed: CompletedRun) -> RunRecord:
    updated = dict(record)
    updated["status"] = completed.status
    updated["exit_code"] = completed.exit_code
    updated["finished_at"] = completed.finished_at
    return updated
