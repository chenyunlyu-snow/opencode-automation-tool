# Opencode Task Runner Design

Date: 2026-03-19

## Goal

Build a Python automation script that reads local coding task description files and completes them by launching separate `opencode` CLI sessions. Each task run should be auditable, configurable, and optionally isolated from other runs. The system must also support intentionally repeating a task multiple times across fresh sessions.

## Scope

This design covers:

- Discovering local task description files
- Applying a default prompt template with optional per-task overrides
- Launching one fresh `opencode` session per task run
- Supporting configurable workspace isolation
- Tracking status, logs, and outcomes for each run
- Supporting intentional repetition and separate retry behavior

This design does not cover:

- Parallel execution
- A web UI or dashboard
- External task sources such as GitHub, Linear, or databases
- Automatic verification via tests or lint as a completion gate

## Recommended Approach

Use a queue runner with lightweight task manifests.

Why this approach:

- Simpler than a full job system
- More flexible than a single thin wrapper script
- Gives each task and run explicit state
- Cleanly supports prompt overrides, isolation modes, repetition, and resumption

## Architecture

The runner processes a `tasks/` directory and expands each task into one or more planned runs based on its metadata. Each run launches a separate `opencode` subprocess and is tracked independently.

Core modules:

- `task_loader`: discovers task files and reads optional sidecar metadata
- `prompt_builder`: renders the final prompt from a template and task content
- `workspace_manager`: prepares shared or isolated working environments
- `session_runner`: launches `opencode`, waits for completion, and captures execution details
- `status_tracker`: writes per-run state and logs for auditing and resume flows
- `cli`: parses user flags such as dry run, filtering, and resume options

## Task Model

Each task is made of:

- A required description file, for example `tasks/fix-login.md`
- An optional metadata sidecar, for example `tasks/fix-login.task.json`

Suggested metadata fields:

- `template`: named prompt template override
- `cwd`: task-specific working directory
- `isolation`: `shared`, `branch`, or `worktree`
- `repeat`: number of intentional fresh-session runs
- `retry_on_failure`: retries allowed for each intentional run
- `enabled`: whether the task should be considered for execution
- `tags`: labels for filtering and grouping

### Repeat Versus Retry

These must remain separate concepts:

- `repeat=3` means run the same task three times on purpose in three fresh `opencode` sessions
- `retry_on_failure=2` means each planned run may be retried up to two additional times when `opencode` exits with failure

Run identifiers should reflect intentional repeats, such as `fix-login#1`, `fix-login#2`, and `fix-login#3`.

## Execution Flow

For each task:

1. Load the description and optional metadata
2. Validate resolved configuration
3. Expand the task into planned runs using `repeat`
4. Resolve the prompt template and render the final prompt
5. Prepare the workspace according to the isolation mode
6. Launch a fresh `opencode` session for one run
7. Wait for process completion
8. Mark the run successful only when `opencode` exits successfully
9. Persist status, logs, and metadata for the run
10. Apply retry rules if needed
11. Continue to the next run or task

## Filesystem Layout

Suggested structure:

```text
config.json
run_tasks.py
tasks/
  fix-login.md
  fix-login.task.json
templates/
  default_prompt.txt
  refactor_prompt.txt
runs/
  20260319-101500-fix-login-1.json
  20260319-101500-fix-login-1.log
```

## Configuration

Global config should define defaults such as:

- `opencode_command`
- `default_template`
- `default_isolation`
- `default_cwd`
- `default_retry_on_failure`
- `tasks_dir`
- `templates_dir`
- `runs_dir`

Per-task metadata overrides global defaults.

`opencode_command` should allow the user to choose the executable or command prefix used to launch sessions, such as `opencode` or `opencode-cli`.

## Prompting Strategy

The default mode should wrap task text in a reusable instruction template. Tasks may optionally select another named template or bypass the default with a task-specific override.

This supports:

- Standardized agent instructions across all tasks
- Per-task specialization when needed
- Future extension without changing the runner core

## Isolation Modes

Supported modes:

- `shared`: run directly in the main workspace
- `branch`: create or switch to a task-specific branch in the main repository
- `worktree`: create a separate worktree directory for the task run

The initial implementation should support configurable mode selection while keeping `shared` as the simplest fallback for non-git environments.

Because the current workspace is not a git repository, branch and worktree support should be designed as optional behaviors that activate only when the target working directory is a valid git repo.

## Status Tracking

Each run should produce a machine-readable status record with fields like:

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

Status values:

- `pending`
- `running`
- `succeeded`
- `failed`
- `skipped`

## Error Handling And Safeguards

Key safeguards:

- Validate task metadata before execution
- Validate that the configured `opencode_command` is present and runnable before starting the batch
- Fail fast on missing templates or invalid configuration
- Record stdout and stderr for every run
- Mark workspace setup failures without attempting to invoke `opencode`
- Keep repeat and retry logic distinct
- Support dry-run output before executing real sessions
- Allow task and tag filtering for targeted runs
- Allow resume of failed runs

## CLI Surface

Initial commands:

```bash
python run_tasks.py
python run_tasks.py --dry-run
python run_tasks.py --task fix-login
python run_tasks.py --tag backend
python run_tasks.py --resume-failed
```

## Testing Strategy

Primary tests should avoid the real `opencode` binary:

- Unit test task discovery
- Unit test metadata merging and validation
- Unit test prompt rendering
- Unit test run expansion for repeat and retry
- Unit test status file generation
- Mock subprocess execution for success and failure paths

Optionally add a lightweight integration test path using a fake command instead of the real CLI.

## Open Decisions

These can be finalized in the implementation plan:

- Exact task metadata schema and validation library
- Exact prompt template variable format
- Branch and worktree naming conventions
- Whether run logs should be plain text or structured JSON plus text
- Whether to support max task count or stop-on-first-failure flags in v1

## Initial Success Criteria

The first usable version should:

- Read task files from disk
- Support global defaults and per-task overrides
- Launch one `opencode` subprocess per intended run
- Support intentional repetition with separate run records
- Mark success from the `opencode` exit code
- Write logs and status records for every run
- Support dry run and task filtering
- Run correctly in non-git and git-backed workspaces
