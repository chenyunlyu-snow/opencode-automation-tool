# Opencode Runner Redesign Design

Date: 2026-03-20

## Goal

Redesign the task runner so it uses OpenCode's documented non-interactive CLI mode, supports optional live output streaming, and stores all generated artifacts in a hierarchy grouped by script execution, task, and run.

## Why This Redesign Is Needed

The current runner launches the configured command by piping prompt text to standard input.
That does not match the documented OpenCode CLI contract for non-interactive automation.
It can also leave runs hanging in interactive flows.

The official CLI documentation uses: opencode run [message...]

The current runner also writes artifacts as loose files and only writes logs after the process exits.
That makes it hard to monitor running tasks and hard to group results from one script invocation.

## Scope

This redesign covers:
- Switching process invocation to opencode run with the rendered prompt
- Preserving opencode_command as the configured executable or wrapper path
- Adding optional live output streaming to console and file
- Changing artifact storage to execution folder, task folder, and run folder
- Keeping repeated runs separate inside the same execution

This redesign does not yet require:
- Parsing format json output
- Managing a persistent opencode serve backend
- Changing task file discovery rules
- Adding a database or external state store

## Recommended Approach

Use a minimal non-interactive redesign.

This means:
- Build the final command as the configured executable plus run plus the rendered prompt
- Keep the current task and config model largely intact
- Replace buffered-only execution with streaming-capable process handling
- Introduce structured artifact folders without changing the conceptual task and run model

## Invocation Model

The runner should treat opencode_command as the base executable or wrapper only.
Examples include opencode, opencode-cli, and an explicit npm shim path.
For each run, the session runner should construct a command in the shape: executable run rendered-prompt
The rendered prompt still comes from the current prompt builder using task Markdown plus a template or raw task text.

## Output Streaming

The session runner should move from subprocess.run to subprocess.Popen so it can stream output incrementally.
Two independent output controls should be supported: stream_console and stream_file.
If stream_console is true, emit process output live to the terminal.
If stream_file is true, append process output live to output.log.
Regardless of streaming mode, still capture complete output for final status handling.

This supports four modes: no live streaming, console-only streaming, file-only streaming, and console plus file streaming together.

## Artifact Layout

All artifacts from one script execution should be grouped under one execution folder.
Recommended structure: runs slash execution-id slash task-id slash run-id slash record.json and output.log.
One script execution creates one execution folder. Each task gets its own folder inside that execution. Each run gets its own folder inside the task folder. All artifacts for that run stay inside its run folder.

## Repeated Runs

Repeated runs should remain explicit sibling run folders under the same task folder within the same execution folder.
This ensures repeated runs never overwrite each other and stay grouped by task and execution batch.

## Status Tracking Changes

Status tracking should continue to produce one machine-readable record per run, but file paths should move into the new run folder layout.
Each run record should include execution_id, task_id, run_id, run_index, attempt_index, status, exit_code, started_at, finished_at, cwd, template_used, isolation_mode, and log_path.
Recommended filenames inside each run folder are record.json and output.log.

## CLI And Config Changes

The redesign should preserve the current core CLI shape while adding streaming controls.
Existing CLI flags to preserve are config, dry-run, task, tag, and resume-failed.
New configuration or CLI controls should be added for stream_console and stream_file.
Exact exposure can be finalized in implementation planning, but the behavior must be configurable.

## Validation Rules

Command validation should continue to reject missing commands for real execution and continue to skip command validation for dry-run mode.
It should also accept explicit executable paths when those files exist.

## Error Handling

The redesigned runner should fail fast for missing templates and missing executable paths.
It should keep run records consistent even if the process exits non-zero and keep streamed logs partial but readable if the process fails mid-run.

## Testing Strategy

Tests should cover command construction using opencode run, dry-run behavior without installed commands, explicit path validation, execution folder creation, task folder creation, run folder creation, live file streaming, and repeated runs staying inside the same execution folder.
Use fake local commands in tests rather than depending on a real OpenCode install.

## Success Criteria

The redesigned runner is successful when it can build a documented non-interactive OpenCode command, launch repeated runs without hanging on stdin assumptions, group one script invocation under one execution folder, group repeated runs under the same task folder, optionally stream output to console and or files, and keep machine-readable run records for each run.
