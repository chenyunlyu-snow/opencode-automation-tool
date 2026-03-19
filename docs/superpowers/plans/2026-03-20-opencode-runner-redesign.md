# Opencode Runner Redesign Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox syntax for tracking.

**Goal:** Redesign the runner to invoke opencode run non-interactively, optionally stream output live, and store artifacts under execution, task, and run folders.

**Architecture:** Keep the current task discovery and prompt rendering layers, but replace stdin-based execution with a command builder plus streaming-capable subprocess handling. Introduce a structured artifact path model so one script invocation creates one execution folder, then task folders, then run folders containing record.json and output.log.

**Tech Stack:** Python 3, standard library, unittest
--- 

## Tasks

### Task 1: Extend config and models
- [ ] Add stream_console and stream_file config support.
- [ ] Add execution-aware fields for execution_id and execution_dir.
- [ ] Update config tests and rerun py -m unittest tests.test_config.ConfigTests -v.

### Task 2: Redesign artifact paths
- [ ] Create one execution folder per invocation under runs.
- [ ] Nest task folders under execution folders and run folders under task folders.
- [ ] Store record.json and output.log inside each run folder and update tests.

### Task 3: Switch to opencode run invocation
- [ ] Add failing tests for building executable plus run plus rendered prompt.
- [ ] Accept explicit executable paths in command validation.
- [ ] Replace stdin-based execution with command-based invocation and rerun focused tests.

### Task 4: Add configurable streaming
- [ ] Add failing tests for stream_console and stream_file behavior.
- [ ] Replace subprocess.run with subprocess.Popen and stream output line by line.
- [ ] Support console-only, file-only, both, and disabled streaming modes.

### Task 5: Wire execution folders through the CLI
- [ ] Create one execution_id per invocation and share it across all planned runs.
- [ ] Keep dry-run free from validation and artifact creation.
- [ ] Verify repeated runs stay in the same execution folder under the same task folder.

### Task 6: Update documentation and verify end to end
- [ ] Update README and AGENTS with opencode run invocation, streaming controls, and execution folder layout.
- [ ] Run py -m unittest discover -s tests -v.
- [ ] Run a manual dry run and one manual fake-command execution to confirm the new layout.

## Risks To Watch
- Prompt quoting must preserve multiline task text safely.
- Streaming logic can deadlock if stdout and stderr are not handled carefully.
- Explicit Windows command wrapper paths must work in both validation and execution.

## Suggested Execution Order
1. Extend config and models.
2. Redesign artifact paths.
3. Switch to opencode run command building.
4. Add configurable streaming.
5. Wire execution folders through the CLI.
6. Update docs and verify end to end.
