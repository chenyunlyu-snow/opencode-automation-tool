import json
import shutil
import unittest
from pathlib import Path
from unittest import mock
from uuid import uuid4

from opencode_runner.config import load_config
from opencode_runner.prompt_builder import render_prompt
from opencode_runner.session_runner import build_run_command, run_session, validate_opencode_command
from opencode_runner.status_tracker import (
    create_execution_id,
    create_run_record,
    expand_runs,
    load_failed_run_ids,
    write_run_log_path,
    write_run_record,
)
from opencode_runner.task_loader import discover_task_files, load_enabled_tasks, load_task_spec
from opencode_runner.workspace_manager import get_worktree_path, is_git_repo, resolve_workspace
import run_tasks


TEST_TMP_ROOT = Path(__file__).resolve().parents[1] / ".tmp-tests"
TEST_TMP_ROOT.mkdir(exist_ok=True)


class RunnerTests(unittest.TestCase):
    def make_temp_dir(self) -> Path:
        path = TEST_TMP_ROOT / uuid4().hex
        path.mkdir(parents=True, exist_ok=False)
        self.addCleanup(lambda: shutil.rmtree(path, ignore_errors=True))
        return path

    def test_discover_tasks_reads_markdown_files(self):
        tasks_dir = self.make_temp_dir()
        (tasks_dir / "a.md").write_text("task a", encoding="utf-8")
        (tasks_dir / "b.txt").write_text("task b", encoding="utf-8")
        found = discover_task_files(tasks_dir)
        self.assertEqual([path.name for path in found], ["a.md"])

    def test_task_loader_reads_sidecar_metadata(self):
        root = self.make_temp_dir()
        config = self._write_config(root)
        task_path = root / "tasks" / "task.md"
        task_path.parent.mkdir(exist_ok=True)
        task_path.write_text("do work", encoding="utf-8")
        task_path.with_suffix(".task.json").write_text(
            json.dumps({"template": "raw", "repeat": 2, "tags": ["backend"]}),
            encoding="utf-8",
        )
        task = load_task_spec(task_path, config)
        self.assertEqual(task.template, "raw")
        self.assertEqual(task.repeat, 2)
        self.assertEqual(task.tags, ["backend"])

    def test_task_loader_skips_disabled_tasks(self):
        root = self.make_temp_dir()
        config = self._write_config(root)
        tasks_dir = root / "tasks"
        tasks_dir.mkdir(exist_ok=True)
        (tasks_dir / "keep.md").write_text("keep", encoding="utf-8")
        (tasks_dir / "skip.md").write_text("skip", encoding="utf-8")
        (tasks_dir / "skip.task.json").write_text(json.dumps({"enabled": False}), encoding="utf-8")
        tasks = load_enabled_tasks(config)
        self.assertEqual([task.task_id for task in tasks], ["keep"])

    def test_render_prompt_uses_default_template(self):
        root = self.make_temp_dir()
        config = self._write_config(root)
        task_path = root / "tasks" / "task.md"
        task_path.parent.mkdir(exist_ok=True)
        task_path.write_text("fix bug", encoding="utf-8")
        task = load_task_spec(task_path, config)
        prompt, template_used = render_prompt(task, config)
        self.assertEqual(template_used, "default_prompt.txt")
        self.assertIn("fix bug", prompt)

    def test_render_prompt_can_bypass_template_with_raw_task_text(self):
        root = self.make_temp_dir()
        config = self._write_config(root)
        task_path = root / "tasks" / "task.md"
        task_path.parent.mkdir(exist_ok=True)
        task_path.write_text("raw text", encoding="utf-8")
        task_path.with_suffix(".task.json").write_text(json.dumps({"template": "raw"}), encoding="utf-8")
        task = load_task_spec(task_path, config)
        prompt, template_used = render_prompt(task, config)
        self.assertEqual(prompt, "raw text")
        self.assertEqual(template_used, "raw")

    def test_expand_runs_creates_one_run_per_repeat(self):
        root = self.make_temp_dir()
        config = self._write_config(root)
        task_path = root / "tasks" / "task.md"
        task_path.parent.mkdir(exist_ok=True)
        task_path.write_text("repeat me", encoding="utf-8")
        task_path.with_suffix(".task.json").write_text(json.dumps({"repeat": 2}), encoding="utf-8")
        task = load_task_spec(task_path, config)
        runs = expand_runs(task, "prompt", root, "shared", "raw")
        self.assertEqual([run.run_id for run in runs], ["task-1", "task-2"])

    def test_execution_id_is_timestamp_like(self):
        execution_id = create_execution_id()
        self.assertRegex(execution_id, r"^\d{8}-\d{6}$")

    def test_execution_folder_groups_all_runs_for_one_invocation(self):
        runs_dir = self.make_temp_dir()
        execution_id = "20260320-101530"
        run_one = mock.Mock(task_id="task", run_index=1, attempt_index=1, run_id="task-1", execution_id=execution_id, cwd=runs_dir, template_used="raw", isolation_mode="shared")
        run_two = mock.Mock(task_id="task", run_index=2, attempt_index=1, run_id="task-2", execution_id=execution_id, cwd=runs_dir, template_used="raw", isolation_mode="shared")
        record_one = create_run_record(run_one, "failed", 1, "start", "finish", write_run_log_path(runs_dir, execution_id, "task", "task-1"))
        record_two = create_run_record(run_two, "failed", 1, "start", "finish", write_run_log_path(runs_dir, execution_id, "task", "task-2"))
        path_one = write_run_record(runs_dir, record_one)
        path_two = write_run_record(runs_dir, record_two)
        self.assertEqual(path_one.parents[2].name, execution_id)
        self.assertEqual(path_two.parents[2].name, execution_id)

    def test_repeated_runs_share_task_folder_but_not_run_folder(self):
        runs_dir = self.make_temp_dir()
        path_one = write_run_log_path(runs_dir, "20260320-101530", "task", "task-1")
        path_two = write_run_log_path(runs_dir, "20260320-101530", "task", "task-2")
        self.assertEqual(path_one.parents[1].name, "task")
        self.assertEqual(path_two.parents[1].name, "task")
        self.assertNotEqual(path_one.parent, path_two.parent)

    def test_run_record_and_log_live_in_run_folder(self):
        runs_dir = self.make_temp_dir()
        log_path = write_run_log_path(runs_dir, "20260320-101530", "task", "task-1")
        run = mock.Mock(task_id="task", run_index=1, attempt_index=1, run_id="task-1", execution_id="20260320-101530", cwd=runs_dir, template_used="raw", isolation_mode="shared")
        record = create_run_record(run, "failed", 1, "start", "finish", log_path)
        record_path = write_run_record(runs_dir, record)
        self.assertEqual(log_path.name, "output.log")
        self.assertEqual(record_path.name, "record.json")
        self.assertEqual(log_path.parent, record_path.parent)

    def test_status_tracker_writes_and_loads_failed_records(self):
        runs_dir = self.make_temp_dir()
        run = mock.Mock(task_id="task", run_index=1, attempt_index=1, run_id="task-1", execution_id="20260320-101530", cwd=runs_dir, template_used="raw", isolation_mode="shared")
        record = create_run_record(run, "failed", 1, "start", "finish", write_run_log_path(runs_dir, "20260320-101530", "task", "task-1"))
        write_run_record(runs_dir, record)
        self.assertEqual(load_failed_run_ids(runs_dir), {"task-1"})

    def test_branch_isolation_falls_back_when_not_git_repo(self):
        root = self.make_temp_dir()
        config = self._write_config(root)
        task_path = root / "tasks" / "task.md"
        task_path.parent.mkdir(exist_ok=True)
        task_path.write_text("task", encoding="utf-8")
        task_path.with_suffix(".task.json").write_text(json.dumps({"isolation": "branch"}), encoding="utf-8")
        task = load_task_spec(task_path, config)
        run = expand_runs(task, "prompt", root, "branch", "raw")[0]
        with mock.patch("opencode_runner.workspace_manager.is_git_repo", return_value=False):
            workspace = resolve_workspace(task, config, run)
        self.assertEqual(workspace.actual_mode, "shared")

    def test_worktree_isolation_creates_per_run_workspace_under_target_repo(self):
        root = self.make_temp_dir()
        config = self._write_config(root)
        task_path = root / "tasks" / "task.md"
        task_path.parent.mkdir(exist_ok=True)
        task_path.write_text("task", encoding="utf-8")
        task_path.with_suffix(".task.json").write_text(json.dumps({"isolation": "worktree"}), encoding="utf-8")
        task = load_task_spec(task_path, config)
        run = expand_runs(task, "prompt", root, "worktree", "raw")[0]
        run.execution_id = "20260320-101530"
        expected_path = get_worktree_path(root, run)
        with (
            mock.patch("opencode_runner.workspace_manager.is_git_repo", return_value=True),
            mock.patch("opencode_runner.workspace_manager.subprocess.run") as run_mock,
        ):
            run_mock.return_value = mock.Mock(returncode=0, stdout="", stderr="")
            workspace = resolve_workspace(task, config, run)
        self.assertEqual(workspace.actual_mode, "worktree")
        self.assertEqual(workspace.cwd, expected_path)
        git_args = run_mock.call_args.args[0]
        self.assertEqual(git_args[:4], ["git", "worktree", "add", "-b"])
        self.assertEqual(git_args[5], str(expected_path))

    def test_worktree_isolation_is_not_created_during_dry_run(self):
        root = self.make_temp_dir()
        config = self._write_config(root)
        task_path = root / "tasks" / "task.md"
        task_path.parent.mkdir(exist_ok=True)
        task_path.write_text("task", encoding="utf-8")
        task_path.with_suffix(".task.json").write_text(json.dumps({"isolation": "worktree"}), encoding="utf-8")
        task = load_task_spec(task_path, config)
        run = expand_runs(task, "prompt", root, "worktree", "raw")[0]
        run.execution_id = "20260320-101530"
        expected_path = get_worktree_path(root, run)
        with (
            mock.patch("opencode_runner.workspace_manager.is_git_repo", return_value=True),
            mock.patch("opencode_runner.workspace_manager.subprocess.run") as run_mock,
        ):
            workspace = resolve_workspace(task, config, run, prepare=False)
        self.assertEqual(workspace.actual_mode, "worktree")
        self.assertEqual(workspace.cwd, expected_path)
        run_mock.assert_not_called()

    def test_is_git_repo_detects_repository(self):
        self.assertTrue(is_git_repo(Path.cwd()))

    def test_validate_command_rejects_missing_executable(self):
        with self.assertRaises(FileNotFoundError):
            validate_opencode_command(["definitely-not-a-real-command"])

    def test_validate_command_accepts_existing_explicit_path(self):
        root = self.make_temp_dir()
        executable = root / "fake.cmd"
        executable.write_text("@echo off\r\necho ok\r\n", encoding="utf-8")
        validate_opencode_command([str(executable)])

    def test_build_run_command_uses_opencode_run_shape(self):
        command = build_run_command(["opencode"], "hello")
        self.assertEqual(command, ["opencode", "run", "hello"])

    def test_build_run_command_flattens_multiline_prompt_for_cli(self):
        command = build_run_command(["opencode"], "line1\n\nline2")
        self.assertEqual(command, ["opencode", "run", "line1 line2"])

    def test_run_session_returns_success_record(self):
        root = self.make_temp_dir()
        run_dir = root / "exec" / "task" / "task-1"
        run_dir.mkdir(parents=True, exist_ok=True)
        log_path = run_dir / "output.log"
        completed = run_session(
            ["py", "-c", "import sys; print('line1'); print('line2')"],
            "hello",
            root,
            log_path,
            stream_console=False,
            stream_file=True,
        )
        self.assertEqual(completed.status, "succeeded")
        self.assertEqual(completed.exit_code, 0)
        self.assertTrue(log_path.exists())
        self.assertIn("line1", log_path.read_text(encoding="utf-8"))

    def test_run_session_tolerates_non_cp936_process_output(self):
        root = self.make_temp_dir()
        run_dir = root / "exec" / "task" / "task-1"
        run_dir.mkdir(parents=True, exist_ok=True)
        log_path = run_dir / "output.log"
        completed = run_session(
            ["py", "-c", "import sys; sys.stdout.buffer.write(bytes([0x61, 0xa4, 0x62]))"],
            "hello",
            root,
            log_path,
            stream_console=False,
            stream_file=True,
        )
        self.assertEqual(completed.status, "succeeded")
        self.assertIn("a", completed.stdout)
        self.assertIn("b", completed.stdout)

    def test_run_session_can_stream_to_console(self):
        root = self.make_temp_dir()
        run_dir = root / "exec" / "task" / "task-1"
        run_dir.mkdir(parents=True, exist_ok=True)
        log_path = run_dir / "output.log"
        with mock.patch("sys.stdout.write") as write_mock:
            completed = run_session(
                ["py", "-c", "print('line1')"],
                "hello",
                root,
                log_path,
                stream_console=True,
                stream_file=False,
            )
        self.assertEqual(completed.status, "succeeded")
        written = "".join(call.args[0] for call in write_mock.call_args_list)
        self.assertIn("line1", written)

    def test_stream_file_can_be_disabled(self):
        root = self.make_temp_dir()
        run_dir = root / "exec" / "task" / "task-1"
        run_dir.mkdir(parents=True, exist_ok=True)
        log_path = run_dir / "output.log"
        run_session(
            ["py", "-c", "print('line1')"],
            "hello",
            root,
            log_path,
            stream_console=False,
            stream_file=False,
        )
        self.assertFalse(log_path.exists())

    def test_cli_dry_run_lists_planned_runs(self):
        root = self.make_temp_dir()
        self._seed_project(root)
        with mock.patch("sys.stdout.write") as write_mock:
            exit_code = run_tasks.main(["--config", str(root / "config.json"), "--dry-run"])
        self.assertEqual(exit_code, 0)
        written = "".join(call.args[0] for call in write_mock.call_args_list)
        self.assertIn("Planned runs", written)

    def test_cli_dry_run_does_not_require_installed_command(self):
        root = self.make_temp_dir()
        self._seed_project(root, command="definitely-not-a-real-command")
        with mock.patch("sys.stdout.write") as write_mock:
            exit_code = run_tasks.main(["--config", str(root / "config.json"), "--dry-run"])
        self.assertEqual(exit_code, 0)
        written = "".join(call.args[0] for call in write_mock.call_args_list)
        self.assertIn("sample-task-1", written)

    def test_cli_places_multiple_task_runs_in_same_execution_folder(self):
        root = self.make_temp_dir()
        self._seed_project(root, command="py -c \"print('done')\"", repeat=2)
        exit_code = run_tasks.main(["--config", str(root / "config.json"), "--task", "sample-task"])
        self.assertEqual(exit_code, 0)
        execution_dirs = [path for path in (root / "runs").iterdir() if path.is_dir()]
        self.assertEqual(len(execution_dirs), 1)
        task_dir = execution_dirs[0] / "sample-task"
        run_dirs = sorted(path.name for path in task_dir.iterdir() if path.is_dir())
        self.assertEqual(run_dirs, ["sample-task-1", "sample-task-2"])

    def _write_config(self, root: Path):
        (root / "config.json").write_text(
            json.dumps(
                {
                    "opencode_command": "py",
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
        (root / "templates").mkdir(exist_ok=True)
        (root / "templates" / "default_prompt.txt").write_text("Task:\n{{task_description}}", encoding="utf-8")
        return load_config(root / "config.json")

    def _seed_project(self, root: Path, command: str | None = None, repeat: int = 1):
        command_value = command or "py -c \"print('ok')\""
        (root / "tasks").mkdir(exist_ok=True)
        (root / "templates").mkdir(exist_ok=True)
        (root / "runs").mkdir(exist_ok=True)
        (root / "templates" / "default_prompt.txt").write_text("Task:\n{{task_description}}", encoding="utf-8")
        (root / "tasks" / "sample-task.md").write_text("do something", encoding="utf-8")
        (root / "tasks" / "sample-task.task.json").write_text(json.dumps({"repeat": repeat}), encoding="utf-8")
        (root / "config.json").write_text(
            json.dumps(
                {
                    "opencode_command": command_value,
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


if __name__ == "__main__":
    unittest.main()
