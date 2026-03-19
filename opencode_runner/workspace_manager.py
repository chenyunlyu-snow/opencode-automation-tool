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


def resolve_workspace(task: TaskSpec, config: GlobalConfig, run: PlannedRun) -> ResolvedWorkspace:
    base_cwd = Path(task.cwd or config.default_cwd).resolve()
    requested_mode = task.isolation or config.default_isolation
    actual_mode = requested_mode
    if requested_mode in {"branch", "worktree"} and not is_git_repo(base_cwd):
        actual_mode = "shared"
    return ResolvedWorkspace(cwd=base_cwd, requested_mode=requested_mode, actual_mode=actual_mode)
