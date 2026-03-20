import subprocess
from pathlib import Path

from opencode_runner.models import GlobalConfig, PlannedRun, ResolvedWorkspace, TaskSpec


def is_git_repo(path: Path) -> bool:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=path,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return False
    return result.returncode == 0 and result.stdout.strip() == "true"


def get_worktree_path(base_cwd: Path, run: PlannedRun) -> Path:
    execution_id = run.execution_id or "planned"
    return base_cwd / ".opencode-worktrees" / execution_id / run.task_id / run.run_id


def get_worktree_branch(run: PlannedRun) -> str:
    execution_id = run.execution_id or "planned"
    return f"opencode/{run.task_id}-{execution_id}-{run.run_index}"


def create_worktree(base_cwd: Path, run: PlannedRun) -> Path:
    worktree_path = get_worktree_path(base_cwd, run)
    if worktree_path.exists():
        return worktree_path
    worktree_path.parent.mkdir(parents=True, exist_ok=True)
    branch_name = get_worktree_branch(run)
    result = subprocess.run(
        ["git", "worktree", "add", "-b", branch_name, str(worktree_path), "HEAD"],
        cwd=base_cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip() or "unknown git worktree error"
        raise RuntimeError(f"Failed to create worktree for {run.run_id}: {message}")
    return worktree_path


def resolve_workspace(task: TaskSpec, config: GlobalConfig, run: PlannedRun, prepare: bool = True) -> ResolvedWorkspace:
    base_cwd = Path(task.cwd or config.default_cwd).resolve()
    requested_mode = task.isolation or config.default_isolation
    actual_mode = requested_mode
    if requested_mode in {"branch", "worktree"} and not is_git_repo(base_cwd):
        actual_mode = "shared"
    if actual_mode != "worktree":
        return ResolvedWorkspace(cwd=base_cwd, requested_mode=requested_mode, actual_mode=actual_mode)
    worktree_cwd = get_worktree_path(base_cwd, run)
    if prepare:
        worktree_cwd = create_worktree(base_cwd, run)
    return ResolvedWorkspace(cwd=worktree_cwd, requested_mode=requested_mode, actual_mode=actual_mode)
