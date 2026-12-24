"""The collection's Python files carry no interpreter line, so each script task names one."""

from pathlib import Path
import re

ROLES = Path(__file__).resolve().parents[1] / "roles"


def test_every_python_script_task_names_its_interpreter():
    tasks = [
        (path.relative_to(ROLES), task)
        for path in sorted(ROLES.glob("*/tasks/**/*.yml"))
        for task in re.split(r"^- name: ", path.read_text(encoding="utf-8"), flags=re.M)
        if "ansible.builtin.script:" in task and ".py" in task
    ]
    assert tasks
    missing = [f"{path}: {task.splitlines()[0]}" for path, task in tasks if "    executable: python3\n" not in task]
    assert not missing, missing
