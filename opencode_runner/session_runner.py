import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from opencode_runner.models import CompletedRun


def validate_opencode_command(command: list[str]) -> None:
    executable = command[0]
    if shutil.which(executable) is None:
        raise FileNotFoundError(f"Configured command not found: {executable}")


def run_session(command: list[str], prompt_text: str, cwd: Path, log_path: Path) -> CompletedRun:
    started_at = datetime.now(UTC).isoformat()
    result = subprocess.run(
        command,
        input=prompt_text,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    finished_at = datetime.now(UTC).isoformat()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(
        f"STDOUT:\n{result.stdout}\n\nSTDERR:\n{result.stderr}",
        encoding="utf-8",
    )
    return CompletedRun(
        status="succeeded" if result.returncode == 0 else "failed",
        exit_code=result.returncode,
        started_at=started_at,
        finished_at=finished_at,
        stdout=result.stdout,
        stderr=result.stderr,
    )
