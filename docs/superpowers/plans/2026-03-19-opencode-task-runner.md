# Opencode Task Runner Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python runner that reads local task files, launches separate `opencode` CLI sessions for each planned run, supports configurable repetition and isolation, and records per-run status and logs.

**Architecture:** The implementation is a small command-line orchestrator centered around task discovery, prompt rendering, workspace preparation, subprocess execution, and persistent run tracking. Configuration flows from a global config file into optional per-task overrides, with each task expanded into explicit run records before execution. The first version keeps execution sequential and treats success strictly as a zero exit status from the configured `opencode_command`.

**Tech Stack:** Python 3, standard library (`argparse`, `json`, `pathlib`, `subprocess`, `datetime`, `tempfile`, `shutil`, `unittest.mock`), `pytest`

---

## Planned File Structure

**Create:**
- `F:\Projects\opencodeAutomation\run_tasks.py`
- `F:\Projects\opencodeAutomation\opencode_runner\__init__.py`
- `F:\Projects\opencodeAutomation\opencode_runner\config.py`
- `F:\Projects\opencodeAutomation\opencode_runner\task_loader.py`
- `F:\Projects\opencodeAutomation\opencode_runner\prompt_builder.py`
- `F:\Projects\opencodeAutomation\opencode_runner\workspace_manager.py`
- `F:\Projects\opencodeAutomation\opencode_runner\session_runner.py`
- `F:\Projects\opencodeAutomation\opencode_runner\status_tracker.py`
- `F:\Projects\opencodeAutomation\opencode_runner\models.py`
- `F:\Projects\opencodeAutomation\config.json`
- `F:\Projects\opencodeAutomation\templates\default_prompt.txt`
- `F:\Projects\opencodeAutomation\tasks\.gitkeep`
- `F:\Projects\opencodeAutomation\runs\.gitkeep`
- `F:\Projects\opencodeAutomation\tests\test_config.py`
- `F:\Projects\opencodeAutomation\tests\test_task_loader.py`
- `F:\Projects\opencodeAutomation\tests\test_prompt_builder.py`
- `F:\Projects\opencodeAutomation\tests\test_workspace_manager.py`
- `F:\Projects\opencodeAutomation\tests\test_session_runner.py`
- `F:\Projects\opencodeAutomation\tests\test_status_tracker.py`
- `F:\Projects\opencodeAutomation\tests\test_cli.py`

**Reference docs:**
- `F:\Projects\opencodeAutomation\docs\superpowers\specs\2026-03-19-opencode-task-runner-design.md`

## Implementation Notes

- Keep module boundaries narrow so each file has one clear responsibility.
- Use plain dataclasses in `models.py` for resolved config, task metadata, and run plans.
- Keep v1 sequential. Do not introduce async execution, worker pools, or external dependencies.
- Treat `repeat` and `retry_on_failure` as separate expansion rules.
- Only enable branch and worktree logic when the resolved working directory is inside a git repository.
- Allow `opencode_command` to be either a simple executable name such as `opencode-cli` or a command prefix tokenized into a subprocess argument list.

### Task 1: Scaffold the package and test harness

**Files:**
- Create: `F:\Projects\opencodeAutomation\opencode_runner\__init__.py`
- Create: `F:\Projects\opencodeAutomation\opencode_runner\models.py`
- Create: `F:\Projects\opencodeAutomation\tests\test_config.py`
- Create: `F:\Projects\opencodeAutomation\tests\test_task_loader.py`
- Create: `F:\Projects\opencodeAutomation\tests\test_prompt_builder.py`
- Create: `F:\Projects\opencodeAutomation\tests\test_workspace_manager.py`
- Create: `F:\Projects\opencodeAutomation\tests\test_session_runner.py`
- Create: `F:\Projects\opencodeAutomation\tests\test_status_tracker.py`
- Create: `F:\Projects\opencodeAutomation\tests\test_cli.py`

- [ ] **Step 1: Create package and tests directories**

Create the Python package folder and the `tests/` folder with empty module placeholders so later tasks can fill them incrementally.

- [ ] **Step 2: Define core dataclasses in `models.py`**

Add minimal dataclasses for:

```python
@dataclass
class GlobalConfig:
    opencode_command: list[str]
    default_template: str
    default_isolation: str
    default_cwd: str
    default_retry_on_failure: int
    tasks_dir: str
    templates_dir: str
    runs_dir: str

@dataclass
class TaskSpec:
    task_id: str
    description_path: Path
    description_text: str
    template: str | None
    cwd: str | None
    isolation: str | None
    repeat: int
    retry_on_failure: int | None
    enabled: bool
    tags: list[str]

@dataclass
class PlannedRun:
    task_id: str
    run_index: int
    attempt_index: int
    prompt_text: str
    cwd: Path
    isolation_mode: str
```

- [ ] **Step 3: Add one smoke test to confirm imports work**

```python
from opencode_runner.models import GlobalConfig, TaskSpec, PlannedRun


def test_models_import():
    assert GlobalConfig
    assert TaskSpec
    assert PlannedRun
```

- [ ] **Step 4: Run the smoke test**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_config.py -v`

Expected: PASS for the import smoke test.

- [ ] **Step 5: Commit scaffold**

```bash
git add opencode_runner tests
git commit -m "chore: scaffold opencode task runner package"
```

### Task 2: Implement global config loading and command parsing

**Files:**
- Create: `F:\Projects\opencodeAutomation\opencode_runner\config.py`
- Create: `F:\Projects\opencodeAutomation\config.json`
- Modify: `F:\Projects\opencodeAutomation\tests\test_config.py`

- [ ] **Step 1: Write failing tests for config loading**

Cover:

```python
def test_load_config_reads_defaults(tmp_path):
    ...


def test_parse_opencode_command_accepts_single_binary():
    ...


def test_parse_opencode_command_accepts_command_prefix():
    ...


def test_validate_config_rejects_missing_required_keys(tmp_path):
    ...
```

- [ ] **Step 2: Run config tests to verify failure**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_config.py -v`

Expected: FAIL because loader and parser functions do not exist yet.

- [ ] **Step 3: Implement config loading**

Add functions in `config.py`:

```python
def load_config(path: Path) -> GlobalConfig:
    ...


def parse_command(value: str | list[str]) -> list[str]:
    ...


def validate_config(raw: dict) -> None:
    ...
```

Implementation requirements:
- Read JSON from `config.json`
- Require `opencode_command`, `default_template`, `default_isolation`, `tasks_dir`, `templates_dir`, and `runs_dir`
- Convert string commands with `shlex.split`
- Preserve list input when already tokenized
- Normalize directory fields without creating them yet

- [ ] **Step 4: Add a default config fixture file**

Create `config.json` with sensible defaults for this repo, including:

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

- [ ] **Step 5: Run config tests**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_config.py -v`

Expected: PASS.

- [ ] **Step 6: Commit config support**

```bash
git add config.json opencode_runner/config.py tests/test_config.py
git commit -m "feat: add global configuration loader"
```

### Task 3: Implement task discovery and metadata resolution

**Files:**
- Create: `F:\Projects\opencodeAutomation\opencode_runner\task_loader.py`
- Create: `F:\Projects\opencodeAutomation\tasks\.gitkeep`
- Modify: `F:\Projects\opencodeAutomation\tests\test_task_loader.py`

- [ ] **Step 1: Write failing tests for task loading**

Cover:

```python
def test_discover_tasks_reads_markdown_files(tmp_path):
    ...


def test_task_loader_reads_sidecar_metadata(tmp_path):
    ...


def test_task_loader_defaults_repeat_to_one(tmp_path):
    ...


def test_task_loader_skips_disabled_tasks(tmp_path):
    ...
```

- [ ] **Step 2: Run task loader tests to verify failure**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_task_loader.py -v`

Expected: FAIL because discovery logic is missing.

- [ ] **Step 3: Implement task discovery**

Add functions:

```python
def discover_task_files(tasks_dir: Path) -> list[Path]:
    ...


def load_task_spec(task_path: Path, config: GlobalConfig) -> TaskSpec:
    ...


def load_enabled_tasks(config: GlobalConfig) -> list[TaskSpec]:
    ...
```

Implementation requirements:
- Treat `.md` files as task descriptions
- Look for adjacent `.task.json` files
- Merge per-task overrides with global defaults
- Default `repeat` to `1`
- Default `enabled` to `True`
- Derive `task_id` from the stem of the markdown file

- [ ] **Step 4: Run task loader tests**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_task_loader.py -v`

Expected: PASS.

- [ ] **Step 5: Commit task discovery**

```bash
git add opencode_runner/task_loader.py tasks/.gitkeep tests/test_task_loader.py
git commit -m "feat: add task discovery and metadata loading"
```

### Task 4: Implement prompt rendering

**Files:**
- Create: `F:\Projects\opencodeAutomation\opencode_runner\prompt_builder.py`
- Create: `F:\Projects\opencodeAutomation\templates\default_prompt.txt`
- Modify: `F:\Projects\opencodeAutomation\tests\test_prompt_builder.py`

- [ ] **Step 1: Write failing tests for template selection and rendering**

Cover:

```python
def test_render_prompt_uses_default_template(tmp_path):
    ...


def test_render_prompt_supports_template_override(tmp_path):
    ...


def test_render_prompt_can_bypass_template_with_raw_task_text(tmp_path):
    ...
```

- [ ] **Step 2: Run prompt builder tests to verify failure**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_prompt_builder.py -v`

Expected: FAIL because renderer functions do not exist.

- [ ] **Step 3: Implement prompt rendering**

Add functions:

```python
def load_template(templates_dir: Path, template_name: str) -> str:
    ...


def render_prompt(task: TaskSpec, config: GlobalConfig) -> str:
    ...
```

Implementation requirements:
- Load the configured template file
- Support per-task template overrides
- Support a sentinel such as `template = "raw"` to use task text directly
- Replace a single placeholder such as `{{task_description}}`

- [ ] **Step 4: Create `default_prompt.txt`**

Use a simple template that wraps the task description, for example:

```text
Read the following coding task and complete it.

Task:
{{task_description}}
```

- [ ] **Step 5: Run prompt tests**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_prompt_builder.py -v`

Expected: PASS.

- [ ] **Step 6: Commit prompt support**

```bash
git add opencode_runner/prompt_builder.py templates/default_prompt.txt tests/test_prompt_builder.py
git commit -m "feat: add prompt template rendering"
```

### Task 5: Implement run expansion and status tracking

**Files:**
- Create: `F:\Projects\opencodeAutomation\opencode_runner\status_tracker.py`
- Create: `F:\Projects\opencodeAutomation\runs\.gitkeep`
- Modify: `F:\Projects\opencodeAutomation\tests\test_status_tracker.py`
- Modify: `F:\Projects\opencodeAutomation\opencode_runner\models.py`

- [ ] **Step 1: Write failing tests for planned runs and status files**

Cover:

```python
def test_expand_runs_creates_one_run_per_repeat():
    ...


def test_status_tracker_writes_pending_and_final_records(tmp_path):
    ...


def test_status_tracker_builds_unique_log_paths(tmp_path):
    ...
```

- [ ] **Step 2: Run status tests to verify failure**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_status_tracker.py -v`

Expected: FAIL because run expansion and status writes are not implemented.

- [ ] **Step 3: Implement run expansion**

Add logic to expand `TaskSpec` into `PlannedRun` entries with:
- one planned run per `repeat`
- initial `attempt_index = 1`
- deterministic run IDs such as `task-id-1`

- [ ] **Step 4: Implement status tracking**

Add functions:

```python
def create_run_record(...):
    ...


def write_run_record(runs_dir: Path, record: dict) -> Path:
    ...


def write_run_log_path(runs_dir: Path, run_id: str) -> Path:
    ...
```

Implementation requirements:
- Create `runs/` if missing
- Write JSON status files
- Track `task_id`, `run_index`, `attempt_index`, `status`, `exit_code`, timestamps, `cwd`, `template_used`, `isolation_mode`, and `log_path`

- [ ] **Step 5: Run status tests**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_status_tracker.py -v`

Expected: PASS.

- [ ] **Step 6: Commit run planning and status tracking**

```bash
git add opencode_runner/models.py opencode_runner/status_tracker.py runs/.gitkeep tests/test_status_tracker.py
git commit -m "feat: add planned runs and status tracking"
```

### Task 6: Implement workspace isolation management

**Files:**
- Create: `F:\Projects\opencodeAutomation\opencode_runner\workspace_manager.py`
- Modify: `F:\Projects\opencodeAutomation\tests\test_workspace_manager.py`

- [ ] **Step 1: Write failing tests for shared and git-aware isolation**

Cover:

```python
def test_resolve_shared_workspace_uses_configured_cwd(tmp_path):
    ...


def test_branch_isolation_falls_back_when_not_git_repo(tmp_path):
    ...


def test_worktree_isolation_falls_back_when_not_git_repo(tmp_path):
    ...
```

- [ ] **Step 2: Run workspace tests to verify failure**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_workspace_manager.py -v`

Expected: FAIL because workspace resolution does not exist.

- [ ] **Step 3: Implement workspace resolution**

Add functions:

```python
def is_git_repo(path: Path) -> bool:
    ...


def resolve_workspace(task: TaskSpec, config: GlobalConfig, run: PlannedRun) -> Path:
    ...
```

Implementation requirements:
- Return the configured cwd for `shared`
- Detect whether git metadata exists before branch or worktree setup
- For v1, if git support is requested in a non-git directory, fall back to shared and record the actual mode used in status
- Stub branch/worktree helpers behind small functions so the behavior can be expanded later

- [ ] **Step 4: Run workspace tests**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_workspace_manager.py -v`

Expected: PASS.

- [ ] **Step 5: Commit workspace management**

```bash
git add opencode_runner/workspace_manager.py tests/test_workspace_manager.py
git commit -m "feat: add workspace isolation management"
```

### Task 7: Implement subprocess execution and command validation

**Files:**
- Create: `F:\Projects\opencodeAutomation\opencode_runner\session_runner.py`
- Modify: `F:\Projects\opencodeAutomation\tests\test_session_runner.py`

- [ ] **Step 1: Write failing tests for command validation and session execution**

Cover:

```python
def test_validate_command_rejects_missing_executable(tmp_path):
    ...


def test_run_session_returns_success_record(monkeypatch, tmp_path):
    ...


def test_run_session_returns_failure_record(monkeypatch, tmp_path):
    ...
```

- [ ] **Step 2: Run session tests to verify failure**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_session_runner.py -v`

Expected: FAIL because execution helpers are missing.

- [ ] **Step 3: Implement command validation**

Add:

```python
def validate_opencode_command(command: list[str]) -> None:
    ...
```

Implementation requirements:
- Use `shutil.which` on the executable token
- Raise a helpful error when not found
- Allow executable names like `opencode` and `opencode-cli`

- [ ] **Step 4: Implement session execution**

Add:

```python
def run_session(command: list[str], prompt_text: str, cwd: Path, log_path: Path) -> CompletedRun:
    ...
```

Implementation requirements:
- Launch the configured command as a subprocess
- Pass the prompt text in the simplest supported way chosen during implementation
- Capture stdout and stderr
- Write logs to the planned log file
- Return exit code, timestamps, and success status

- [ ] **Step 5: Run session tests**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_session_runner.py -v`

Expected: PASS.

- [ ] **Step 6: Commit session execution**

```bash
git add opencode_runner/session_runner.py tests/test_session_runner.py
git commit -m "feat: add opencode session execution"
```

### Task 8: Implement CLI orchestration

**Files:**
- Create: `F:\Projects\opencodeAutomation\run_tasks.py`
- Modify: `F:\Projects\opencodeAutomation\tests\test_cli.py`
- Modify: `F:\Projects\opencodeAutomation\opencode_runner\config.py`
- Modify: `F:\Projects\opencodeAutomation\opencode_runner\task_loader.py`
- Modify: `F:\Projects\opencodeAutomation\opencode_runner\prompt_builder.py`
- Modify: `F:\Projects\opencodeAutomation\opencode_runner\workspace_manager.py`
- Modify: `F:\Projects\opencodeAutomation\opencode_runner\session_runner.py`
- Modify: `F:\Projects\opencodeAutomation\opencode_runner\status_tracker.py`

- [ ] **Step 1: Write failing CLI tests**

Cover:

```python
def test_cli_dry_run_lists_planned_runs(tmp_path, capsys):
    ...


def test_cli_task_filter_runs_one_task(monkeypatch, tmp_path):
    ...


def test_cli_resume_failed_only_selects_failed_runs(tmp_path):
    ...
```

- [ ] **Step 2: Run CLI tests to verify failure**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_cli.py -v`

Expected: FAIL because the main orchestration entrypoint does not exist.

- [ ] **Step 3: Implement argument parsing and orchestration**

Add CLI flags:
- `--config`
- `--dry-run`
- `--task`
- `--tag`
- `--resume-failed`

Implementation requirements:
- Load config
- Validate `opencode_command`
- Load enabled tasks
- Apply task and tag filters
- Expand tasks into planned runs
- If `--resume-failed`, only select runs previously marked failed
- In dry-run mode, print a concise execution summary and exit without subprocess calls
- Otherwise orchestrate workspace resolution, prompt rendering, subprocess execution, and status updates

- [ ] **Step 4: Run CLI tests**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_cli.py -v`

Expected: PASS.

- [ ] **Step 5: Commit CLI orchestration**

```bash
git add run_tasks.py opencode_runner tests/test_cli.py
git commit -m "feat: add task runner cli"
```

### Task 9: Verify end-to-end behavior with a fake command

**Files:**
- Modify: `F:\Projects\opencodeAutomation\tests\test_cli.py`
- Modify: `F:\Projects\opencodeAutomation\tests\test_session_runner.py`

- [ ] **Step 1: Add an integration-style test using a fake executable**

Example:

```python
def test_cli_executes_repeated_task_with_fake_command(tmp_path):
    ...
```

Test requirements:
- Use `py -c` or another deterministic local command as the configured executable
- Create one task with `repeat = 2`
- Assert that two separate run records are produced
- Assert that both are marked successful

- [ ] **Step 2: Run the focused integration test**

Run: `pytest F:\Projects\opencodeAutomation\tests\test_cli.py -k repeated_task -v`

Expected: PASS.

- [ ] **Step 3: Commit integration coverage**

```bash
git add tests/test_cli.py tests/test_session_runner.py
git commit -m "test: add repeated task integration coverage"
```

### Task 10: Final verification and usage polish

**Files:**
- Modify: `F:\Projects\opencodeAutomation\run_tasks.py`
- Modify: `F:\Projects\opencodeAutomation\config.json`
- Modify: `F:\Projects\opencodeAutomation\templates\default_prompt.txt`

- [ ] **Step 1: Add helpful CLI output**

Ensure the script prints:
- planned run counts in dry-run mode
- task IDs while executing
- success or failure summary at the end

- [ ] **Step 2: Run the full test suite**

Run: `pytest F:\Projects\opencodeAutomation\tests -v`

Expected: PASS for all tests.

- [ ] **Step 3: Run a manual dry run**

Run: `py F:\Projects\opencodeAutomation\run_tasks.py --dry-run`

Expected: lists discovered tasks and planned repeated runs without calling `opencode`.

- [ ] **Step 4: Run one manual fake-command execution**

Temporarily set `opencode_command` in `config.json` to a deterministic local command and run:

`py F:\Projects\opencodeAutomation\run_tasks.py --task sample-task`

Expected: one or more run records appear under `runs/` with status `succeeded`.

- [ ] **Step 5: Commit final polish**

```bash
git add run_tasks.py config.json templates/default_prompt.txt tests
git commit -m "feat: finalize opencode task runner"
```

## Risks To Watch

- Passing prompt text to the real `opencode` CLI depends on its exact invocation contract. Confirm that interface before implementing `run_session`.
- Resuming failed runs can become ambiguous if task files change between runs. Use recorded run IDs and status files as the source of truth.
- Branch and worktree isolation should stay deliberately minimal in v1 to avoid hidden git side effects.

## Suggested Execution Order

1. Tasks 1-4 establish configuration, loading, and prompt rendering.
2. Tasks 5-7 add run planning, status persistence, workspace handling, and subprocess execution.
3. Tasks 8-10 wire the CLI together and verify behavior end to end.
