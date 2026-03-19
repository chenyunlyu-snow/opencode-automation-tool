# Opencode Automation

A Python task runner for automating repeatable `opencode` CLI sessions from local task files.

This project is designed for cases where you want to:

- store coding tasks as files on disk
- run them in fresh `opencode` sessions
- repeat the same task multiple times intentionally
- keep per-run logs and status records
- optionally filter work by task or tag

## What It Does

The runner reads task descriptions from `tasks/`, wraps them in a prompt template, launches the configured `opencode` command, and records the result of each run in `runs/`.

Each task can be configured with optional sidecar metadata to control things like:

- which template to use
- which working directory to run in
- whether to request shared or isolated workspace behavior
- how many times the task should run
- whether the task is enabled
- which tags it belongs to

## How It Works

At a high level, the flow is:

1. Load `config.json`
2. Discover task files in `tasks/`
3. Read optional `*.task.json` sidecars
4. Render a final prompt from a template or raw task text
5. Expand one task into one or more planned runs using `repeat`
6. Validate the configured `opencode_command`
7. Execute each run as a separate subprocess
8. Write status JSON and log files into `runs/`

Success is currently defined as:

- the configured command exits with code `0`

## Repository Layout

```text
.
|-- AGENTS.md
|-- README.md
|-- config.json
|-- run_tasks.py
|-- opencode_runner/
|   |-- config.py
|   |-- models.py
|   |-- prompt_builder.py
|   |-- session_runner.py
|   |-- status_tracker.py
|   |-- task_loader.py
|   `-- workspace_manager.py
|-- tasks/
|-- templates/
|-- runs/
|-- tests/
`-- docs/
    `-- superpowers/
```

## Requirements

- Windows with `py` available, or another environment where the script can be adapted to your Python launcher
- Python 3
- A runnable `opencode` command, or an alternate command configured in `config.json`

Important:

- the default config uses `opencode`
- if `opencode` is not installed on your machine, you must change `opencode_command` before real runs will work

## Quick Start

### 1. Configure the command

Edit [config.json](F:\Projects\opencodeAutomation\config.json):

```json
{
  "opencode_command": "opencode",
  "default_template": "default_prompt.txt",
  "default_isolation": "shared",
  "default_cwd": ".",
  "default_retry_on_failure": 0,
  "tasks_dir": "tasks",
  "templates_dir": "templates",
  "runs_dir": "runs"
}
```

Field guide:

- `opencode_command`
  - type: string or command prefix string
  - examples: `opencode`, `opencode-cli`, `py -c "import sys; sys.stdin.read(); print('ok')"`
- `default_template`
  - type: string
  - supported values: a filename from `templates/`
  - current value: `default_prompt.txt`
- `default_isolation`
  - type: string
  - supported values: `shared`, `branch`, `worktree`
  - recommended starting value: `shared`
- `default_cwd`
  - type: string path
  - supported values: `.`, a relative path, or an absolute path
- `default_retry_on_failure`
  - type: integer
  - supported values: `0` or higher
- `tasks_dir`
  - type: string path
  - typical value: `tasks`
- `templates_dir`
  - type: string path
  - typical value: `templates`
- `runs_dir`
  - type: string path
  - typical value: `runs`

You can change `opencode_command` to match what exists on your machine, for example:

- `opencode`
- `opencode-cli`
- `py -c "import sys; sys.stdin.read(); print('ok')"` for a local fake-command test

Example local development config when `opencode` is not installed:

```json
{
  "opencode_command": "py -c \"import sys; sys.stdin.read(); print('ok')\"",
  "default_template": "default_prompt.txt",
  "default_isolation": "shared",
  "default_cwd": ".",
  "default_retry_on_failure": 0,
  "tasks_dir": "tasks",
  "templates_dir": "templates",
  "runs_dir": "runs"
}
```

Recommended configuration rules:

- keep `tasks_dir`, `templates_dir`, and `runs_dir` as relative paths unless you intentionally want outputs elsewhere
- start with `default_isolation = "shared"` unless you are actively developing git-aware isolation behavior
- keep `default_template = "default_prompt.txt"` unless you add more templates
- leave `default_retry_on_failure = 0` until you explicitly want retries
- when getting started, change only `opencode_command` first

### 2. Add a task

Create a Markdown file in `tasks/`.

Example: `tasks/fix-login.md`

```md
Investigate the login flow and fix the bug where valid users are rejected after password reset.
Update the code and keep the change minimal.
```

### 3. Optionally add task metadata

Create `tasks/fix-login.task.json`:

```json
{
  "template": "default_prompt.txt",
  "repeat": 2,
  "isolation": "shared",
  "enabled": true,
  "tags": ["backend", "auth"]
}
```

Supported metadata fields:

- `template`
  - supported values: template filename from `templates/` or `raw`
- `cwd`
  - supported values: relative or absolute path string
- `isolation`
  - supported values: `shared`, `branch`, `worktree`
- `repeat`
  - supported values: integer `1` or higher
- `retry_on_failure`
  - supported values: integer `0` or higher
- `enabled`
  - supported values: `true`, `false`
- `tags`
  - supported values: array of strings

### 4. Run a dry run

```bash
py run_tasks.py --dry-run
```

### 5. Run a task

```bash
py run_tasks.py --task fix-login
```

## Command Examples

Run everything:

```bash
py run_tasks.py
```

Dry run:

```bash
py run_tasks.py --dry-run
```

Run one task:

```bash
py run_tasks.py --task fix-login
```

Run tasks with a tag:

```bash
py run_tasks.py --tag backend
```

Resume only previously failed runs:

```bash
py run_tasks.py --resume-failed
```

Use a different config file:

```bash
py run_tasks.py --config path\\to\\config.json
```

## Run Arguments

The runner supports these command-line arguments:

### `--config`

Use a specific config file instead of the default `config.json`.

Example:

```bash
py run_tasks.py --config .\\local-config.json
```

Use this when:

- you want a different `opencode_command`
- you want to test with a temporary local config
- you want separate configs for different environments

### `--dry-run`

Show the runs that would be executed without launching the configured command.

Example:

```bash
py run_tasks.py --dry-run
```

Use this when:

- checking that tasks were discovered correctly
- confirming `repeat` expansion
- confirming task filters before a real run

### `--task`

Run only one task by task ID.

Example:

```bash
py run_tasks.py --task fix-login
```

The task ID is the Markdown filename without the `.md` extension.

### `--tag`

Run only tasks whose sidecar metadata includes a given tag.

Example:

```bash
py run_tasks.py --tag backend
```

Use this when:

- grouping related work
- running only a subset of tasks
- separating backend, frontend, or refactor tasks

### `--resume-failed`

Run only the runs that were previously recorded as failed in `runs/`.

Example:

```bash
py run_tasks.py --resume-failed
```

Use this when:

- retrying failed runs without re-running successful ones
- continuing a previous batch after fixing the environment or command

## Templates

Prompt templates live in `templates/`.

The default template is:

```text
Read the following coding task and complete it.

Task:
{{task_description}}
```

If a task sidecar sets:

```json
{
  "template": "raw"
}
```

the runner uses the task Markdown content directly without wrapping it in a template.

## Outputs

Each run writes two files into `runs/`:

- `<run-id>.json`
- `<run-id>.log`

Example run IDs:

- `fix-login-1`
- `fix-login-2`

The JSON record includes fields such as:

- `task_id`
- `run_index`
- `attempt_index`
- `status`
- `exit_code`
- `started_at`
- `finished_at`
- `cwd`
- `template_used`
- `isolation_mode`
- `log_path`

## Testing

Run the automated tests with:

```bash
py -m unittest discover -s tests -v
```

## Current Limitations

- Real `opencode` behavior depends on the exact CLI contract available on your machine
- Success is based only on process exit code, not lint/test verification
- Execution is sequential
- Branch and worktree isolation currently fall back when the target directory is not usable as a git repo
- The repo currently uses standard-library `unittest` instead of `pytest`

## Troubleshooting

If the runner says the configured command is not found:

- check that `opencode_command` matches an installed executable
- try `opencode-cli` if your machine uses that name instead of `opencode`
- use a fake command first to verify the runner itself is working

If you want to test the runner without a real `opencode` install:

- create a temporary config file with:

```json
{
  "opencode_command": "py -c \"import sys; sys.stdin.read(); print('ok')\""
}
```

and keep the rest of the config the same.

## Additional Documentation

For deeper design context, see:

- [Spec](F:\Projects\opencodeAutomation\docs\superpowers\specs\2026-03-19-opencode-task-runner-design.md)
- [Implementation Plan](F:\Projects\opencodeAutomation\docs\superpowers\plans\2026-03-19-opencode-task-runner.md)
