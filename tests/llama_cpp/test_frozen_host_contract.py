"""Keep disabled services stopped across convergence and handler runs."""

from pathlib import Path

import jinja2
import yaml
from ansible.plugins.filter.core import FilterModule

ROOT = Path(__file__).resolve().parents[2]


ROLE = ROOT / "roles/llama_cpp"
HANDLERS = yaml.safe_load((ROLE / "handlers/main.yml").read_text())
DEFAULTS: dict = {}
for _defaults_file in sorted((ROLE / "defaults/main").glob("*.yml")):
    DEFAULTS.update(yaml.safe_load(_defaults_file.read_text()))
TASKS_YAML = yaml.safe_load((ROLE / "tasks/main.yml").read_text())

SERVE_TOGGLE = "llama_cpp_service_enabled"
MAX_PARAM_BILLIONS = 14


def test_restart_handler_requires_the_enabled_active_service() -> None:
    """Queued changes must not restart a missing or non-serving unit."""
    restarting = [
        h for h in HANDLERS if h.get("ansible.builtin.systemd", {}).get("state") == "restarted"
    ]
    facts = [h for h in HANDLERS if "ansible.builtin.service_facts" in h]

    assert len(restarting) == 1
    assert len(facts) == 1
    assert facts[0].get("listen") == "Restart llama-server"
    assert facts[0].get("when") == SERVE_TOGGLE
    assert HANDLERS.index(facts[0]) < HANDLERS.index(restarting[0])
    assert restarting[0].get("when") == [
        SERVE_TOGGLE,
        "ansible_facts.services.get('llama-server.service', {}).get('state', '') == 'running'",
    ]


def test_the_service_state_task_follows_the_serve_toggle_both_ways() -> None:
    service = next(
        task["ansible.builtin.systemd"] for task in TASKS_YAML
        if task.get("ansible.builtin.systemd", {}).get("name") == "llama-server"
        and "enabled" in task["ansible.builtin.systemd"]
    )
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.filters.update(FilterModule().filters())
    for enabled, state in [(True, "started"), (False, "stopped")]:
        assert env.from_string(service["state"]).render({SERVE_TOGGLE: enabled}) == state
        assert env.from_string(service["enabled"]).render({SERVE_TOGGLE: enabled}) == str(enabled)


def test_default_models_are_within_the_parameter_ceiling() -> None:
    """Every default model declares its size below the enforced group ceiling."""
    models = DEFAULTS["llama_cpp_models"]

    assert models, "expected models; the size check below would be vacuous without them"
    for model in models:
        assert "param_billions" in model, f"{model['name']!r} has no param_billions to check"
        assert model["param_billions"] < MAX_PARAM_BILLIONS, (
            f"{model['name']!r} is {model['param_billions']}B, at or over the {MAX_PARAM_BILLIONS}B limit"
        )


def test_the_guard_file_is_actually_included() -> None:
    assert any(task.get("ansible.builtin.include_tasks") == "guards.yml" for task in TASKS_YAML)


def test_the_converge_time_size_guard_is_still_wired() -> None:
    guards = yaml.safe_load((ROLE / "tasks/guards.yml").read_text())
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    checks = [
        env.compile_expression(condition)
        for task in guards if task.get("when") == "'llm_fast_group' in group_names"
        for condition in task["ansible.builtin.assert"]["that"] if "param_billions" in condition
    ]
    assert all(check(llama_cpp_models=[{"param_billions": MAX_PARAM_BILLIONS - 1}]) for check in checks)
    for invalid in ({}, {"param_billions": MAX_PARAM_BILLIONS}, {"param_billions": MAX_PARAM_BILLIONS + 1}):
        assert not all(check(llama_cpp_models=[invalid]) for check in checks)


def test_retired_units_stop_before_llama_server_starts() -> None:
    """A unit from an earlier serving path holds the same port and the card, so
    it must stop before the first task that starts llama-server."""
    names = [t["name"] for t in TASKS_YAML]
    assert names.index("Retire other serving units on this guest") < names.index("Enable and start llama-server")
    assert DEFAULTS["llama_cpp_retired_units"] == []
    retire = yaml.safe_load((ROLE / "tasks" / "retire-units.yml").read_text())
    stop = next(t for t in retire if t["name"] == "Stop and disable the retired serving units")
    assert stop["ansible.builtin.systemd_service"]["state"] == "stopped"
    assert stop["ansible.builtin.systemd_service"]["enabled"] is False


def test_retire_llama_swap_removes_exactly_the_known_paths() -> None:
    """Remove the retired unit and its configuration."""
    remove_task = next(
        t for t in TASKS_YAML if t["name"] == "Remove the retired llama-swap unit, drop-in, config and binary"
    )
    retire = next(
        task for task in TASKS_YAML if task.get("ansible.builtin.include_tasks") == "retire-legacy-llama-swap.yml"
    )
    assert TASKS_YAML.index(retire) < TASKS_YAML.index(remove_task)
    assert remove_task["loop"] == [
        "/etc/systemd/system/llama-swap.service",
        "/etc/systemd/system/llama-swap.service.d/99-restart-policy.conf",
        "/etc/llama-swap",
        "/usr/local/bin/llama-swap",
    ]
