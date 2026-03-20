import argparse
from pathlib import Path

from opencode_runner.config import load_config
from opencode_runner.prompt_builder import render_prompt
from opencode_runner.session_runner import build_run_command, run_session, validate_opencode_command
from opencode_runner.status_tracker import (
    apply_completed_run,
    create_execution_id,
    create_run_record,
    expand_runs,
    load_failed_run_ids,
    utc_now,
    write_run_log_path,
    write_run_record,
)
from opencode_runner.task_loader import load_enabled_tasks
from opencode_runner.workspace_manager import resolve_workspace


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run opencode tasks from local files.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--task")
    parser.add_argument("--tag")
    parser.add_argument("--resume-failed", action="store_true")
    return parser


def _filter_tasks(tasks, task_id=None, tag=None):
    filtered = tasks
    if task_id:
        filtered = [task for task in filtered if task.task_id == task_id]
    if tag:
        filtered = [task for task in filtered if tag in task.tags]
    return filtered


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = load_config(Path(args.config).resolve())
    tasks = _filter_tasks(load_enabled_tasks(config), args.task, args.tag)
    failed_run_ids = load_failed_run_ids(Path(config.runs_dir)) if args.resume_failed else None
    execution_id = create_execution_id()

    planned_runs = []
    for task in tasks:
        prompt_text, template_used = render_prompt(task, config)
        seed_runs = expand_runs(
            task,
            prompt_text,
            Path(task.cwd or config.default_cwd).resolve(),
            task.isolation or config.default_isolation,
            template_used,
        )
        for run in seed_runs:
            run.execution_id = execution_id
            workspace = resolve_workspace(task, config, run, prepare=not args.dry_run)
            run.cwd = workspace.cwd
            run.isolation_mode = workspace.actual_mode
            planned_runs.append(run)

    if failed_run_ids is not None:
        planned_runs = [run for run in planned_runs if run.run_id in failed_run_ids]

    if args.dry_run:
        print(f"Planned runs: {len(planned_runs)}")
        for run in planned_runs:
            print(f"- {run.run_id} ({run.isolation_mode})")
        return 0

    validate_opencode_command(config.opencode_command)

    succeeded = 0
    failed = 0
    for run in planned_runs:
        print(f"Running {run.run_id}")
        log_path = write_run_log_path(Path(config.runs_dir), execution_id, run.task_id, run.run_id)
        pending_record = create_run_record(
            run=run,
            status="running",
            exit_code=None,
            started_at=utc_now(),
            finished_at=None,
            log_path=log_path,
        )
        write_run_record(Path(config.runs_dir), pending_record)
        completed = run_session(
            build_run_command(config.opencode_command, run.prompt_text),
            run.prompt_text,
            run.cwd,
            log_path,
            stream_console=config.stream_console,
            stream_file=config.stream_file,
        )
        final_record = apply_completed_run(pending_record, completed)
        write_run_record(Path(config.runs_dir), final_record)
        if completed.status == "succeeded":
            succeeded += 1
        else:
            failed += 1

    print(f"Completed runs: {len(planned_runs)}; succeeded: {succeeded}; failed: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
