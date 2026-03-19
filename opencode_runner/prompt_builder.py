from pathlib import Path

from opencode_runner.models import GlobalConfig, TaskSpec


def load_template(templates_dir: Path, template_name: str) -> str:
    template_path = templates_dir / template_name
    if not template_path.exists():
        raise FileNotFoundError(f"Template not found: {template_path}")
    return template_path.read_text(encoding="utf-8")


def render_prompt(task: TaskSpec, config: GlobalConfig) -> tuple[str, str]:
    template_name = task.template or config.default_template
    if template_name == "raw":
        return task.description_text, template_name
    template_text = load_template(Path(config.templates_dir), template_name)
    return template_text.replace("{{task_description}}", task.description_text), template_name
