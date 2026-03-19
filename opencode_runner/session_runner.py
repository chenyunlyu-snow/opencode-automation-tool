import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from opencode_runner.models import CompletedRun


def build_run_command(command: list[str], prompt_text: str) -> list[str]:
    return [*command, "run", prompt_text]


def validate_opencode_command(command: list[str]) -> None:
    executable = command[0]
    explicit_path = Path(executable)
    if explicit_path.is_file():
        return
    if shutil.which(executable) is None:
        raise FileNotFoundError(f"Configured command not found: {executable}")


def run_session(
    command: list[str],
    prompt_text: str,
    cwd: Path,
    log_path: Path,
    *,
    stream_console: bool,
    stream_file: bool,
) -> CompletedRun:
    del prompt_text
    started_at = datetime.now(UTC).isoformat()
    stdout_chunks: list[str] = []
    log_handle = None
    try:
        if stream_file:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_handle = log_path.open("w", encoding="utf-8")
        with subprocess.Popen(
            command,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        ) as process:
            assert process.stdout is not None
            for line in process.stdout:
                stdout_chunks.append(line)
                if stream_console:
                    sys.stdout.write(line)
                    sys.stdout.flush()
                if log_handle is not None:
                    log_handle.write(line)
                    log_handle.flush()
            process.stdout.close()
            returncode = process.wait()
    finally:
        if log_handle is not None:
            log_handle.close()
    finished_at = datetime.now(UTC).isoformat()
    stdout = "".join(stdout_chunks)
    return CompletedRun(
        status="succeeded" if returncode == 0 else "failed",
        exit_code=returncode,
        started_at=started_at,
        finished_at=finished_at,
        stdout=stdout,
        stderr="",
    )
