# AGENTS.md

## Purpose

This repository contains a Python task orchestrator for running repeatable `opencode` CLI sessions from local task files.

Primary entrypoint:

- `run_tasks.py`

Core package:

- `opencode_runner/`

## Repo Map

- `run_tasks.py`: CLI entrypoint for discovering tasks, planning runs, and executing sessions
- `opencode_runner/config.py`: global config loading and command parsing
- `opencode_runner/task_loader.py`: task discovery and sidecar metadata loading
- `opencode_runner/prompt_builder.py`: prompt template loading and rendering
- `opencode_runner/workspace_manager.py`: workspace resolution and git-aware isolation fallback
- `opencode_runner/session_runner.py`: non-interactive command building, validation, and output streaming
- `opencode_runner/status_tracker.py`: execution IDs, run planning, status records, and artifact paths
- `opencode_runner/models.py`: shared dataclasses
- `config.json`: default runtime configuration
- `tasks/`: task description files and optional sidecar metadata
- `templates/`: prompt templates
- `runs/`: generated status JSON files and logs
- `tests/`: automated verification suite
- `docs/superpowers/specs/`: design specs
- `docs/superpowers/plans/`: implementation plans

## Operating Rules

- Keep changes module-focused. Do not collapse multiple responsibilities into one file without a strong reason.
- Preserve `opencode_command` as a user-configurable setting in `config.json`.
- Keep `repeat` and failure retry behavior as separate concepts.
- Prefer task-specific overrides in adjacent `*.task.json` files instead of hardcoding special cases.
- Treat `shared`, `branch`, and `worktree` as requested isolation modes, but allow fallback when the target working directory is not a git repo.
- Invoke the CLI in documented non-interactive mode by building `opencode run <prompt>` from the configured base command.
- Record artifacts under `runs/<execution-id>/<task-id>/<run-id>/` rather than inventing alternate output locations.
- When changing behavior, update tests in `tests/test_config.py` or `tests/test_runner.py` to cover it.

## How To Use The Script

### 1. Configure the command

Edit `config.json` and set:

- `opencode_command` to the executable or command prefix available on the machine

Examples:

- `"opencode"`
- `"opencode-cli"`
- `"C:/Users/steve/AppData/Roaming/npm/opencode.cmd"`
- `"py -c \"print('ok')\""` for local fake-command verification

Field guide:

- `opencode_command`
  - type: string or list of strings
  - supported values: real executable name, wrapper name, or explicit executable path
- `default_template`
  - type: string
  - supported values: a filename from `templates/`
  - current default: `default_prompt.txt`
- `default_isolation`
  - type: string
  - supported values: `shared`, `branch`, `worktree`
- `default_cwd`
  - type: string path
  - supported values: `.`, a relative path, or an absolute path
- `default_retry_on_failure`
  - type: integer
  - supported values: `0` or higher
- `stream_console`
  - type: boolean
  - supported values: `true`, `false`
  - effect: live-print output while a run is active
- `stream_file`
  - type: boolean
  - supported values: `true`, `false`
  - effect: write `output.log` incrementally while a run is active
- `tasks_dir`
  - type: string path
  - typical value: `tasks`
- `templates_dir`
  - type: string path
  - typical value: `templates`
- `runs_dir`
  - type: string path
  - typical value: `runs`

Important:

- The current default config points to `opencode`
- If `opencode` is not installed, real runs will fail command validation until `opencode_command` is changed

### 2. Add tasks

Create task description files in `tasks/`:

- `tasks/fix-login.md`
- `tasks/refactor-parser.md`

Optional sidecar metadata goes next to the task:

- `tasks/fix-login.task.json`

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

Example sidecar:

```json
{
  "template": "default_prompt.txt",
  "repeat": 2,
  "isolation": "shared",
  "enabled": true,
  "tags": ["backend"]
}
```

### 3. Run the runner

Dry run:

```bash
py run_tasks.py --dry-run
```

Run one task:

```bash
py run_tasks.py --task fix-login
```

Run by tag:

```bash
py run_tasks.py --tag backend
```

Resume only previously failed runs:

```bash
py run_tasks.py --resume-failed
```

Use a non-default config:

```bash
py run_tasks.py --config path\\to\\config.json
```

### Argument Reference

- `--config`: use a specific config file instead of the default `config.json`
- `--dry-run`: print planned runs without executing the configured command
- `--task`: run only the task whose ID matches the Markdown filename stem
- `--tag`: run only tasks whose sidecar metadata contains the given tag
- `--resume-failed`: re-run only runs previously recorded as failed in `runs/`

### 4. Check outputs

The runner writes outputs to grouped execution folders:

```text
runs/
  <execution-id>/
    <task-id>/
      <run-id>/
        record.json
        output.log
```

Rules:

- one script invocation creates one execution folder
- repeated runs for a task become sibling run folders under the same task folder
- `record.json` stores machine-readable run metadata
- `output.log` stores live-streamed or final command output
- when `isolation` is `worktree`, the actual code workspace lives under the target repo at `.opencode-worktrees/<execution-id>/<task-id>/<run-id>/`

## Verification

Run the test suite with:

```bash
py -m unittest discover -s tests -v
```

When `opencode` is not installed locally:

- keep `config.json` unchanged if you are preserving production defaults
- use a temporary config file with a fake command such as `py -c "print('ok')"` for manual verification

## Environment Notes

- `.tmp-tests/`, `.tmp-manual/`, `.venv/`, `__pycache__/`, and `*.pyc` are ignored
- Some sandboxed environments may leave behind inaccessible temp directories under `.tmp-tests/`; do not build product logic around them
- The current automated tests use standard-library `unittest`

## Reference Docs

For deeper context, read:

- `docs/superpowers/specs/2026-03-19-opencode-task-runner-design.md`
- `docs/superpowers/plans/2026-03-19-opencode-task-runner.md`
- `docs/superpowers/specs/2026-03-20-opencode-runner-redesign-design.md`
- `docs/superpowers/plans/2026-03-20-opencode-runner-redesign.md`
