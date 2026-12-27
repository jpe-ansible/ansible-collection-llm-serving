"""Keep benchmark-only model artifacts registered without entering serving profiles."""

from pathlib import Path

import jinja2
import yaml
from ansible.plugins.filter.mathstuff import difference

REPO_ROOT = Path(__file__).resolve().parents[2]
ENGINE_ROLES = ("nvidia_gpu_guest", "llm_gpu_serving")


def test_engine_and_cache_sync_loaders_include_stage0_artifacts():
    loader = yaml.safe_load(
        (REPO_ROOT / "roles/llm_gpu_serving" / "tasks/load-artifacts.yml").read_text()
    )
    loader_pattern = loader[0]["ansible.builtin.include_vars"]["files_matching"]
    assert "llm_gpu_serving_artifact_files_matching" in loader_pattern
    assert ".*artifacts.*" in loader_pattern
    for role in ENGINE_ROLES:
        role_root = (REPO_ROOT / "roles" / role)
        load_tasks = yaml.safe_load((role_root / "tasks/load-registry.yml").read_text())
        cache_tasks = yaml.safe_load((role_root / "tasks/cache-sync.yml").read_text())

        for tasks in (load_tasks, cache_tasks):
            if role == "llm_gpu_serving":
                assert any(
                    isinstance(task.get("ansible.builtin.include_tasks"), dict)
                    and task["ansible.builtin.include_tasks"].get("file") == "load-artifacts.yml"
                    and "-mlx" in task.get("vars", {}).get(
                        "llm_gpu_serving_artifact_files_matching", ""
                    )
                    for task in tasks
                )
            else:
                assert any(
                    task.get("ansible.builtin.include_role") == {
                        "name": "jpe_ansible.llm_serving.llm_gpu_serving",
                        "tasks_from": "load-artifacts.yml",
                    }
                    for task in tasks
                )
                assert any(
                    task.get("ansible.builtin.set_fact", {}).get(f"{role}_model_artifacts")
                    == "{{ llm_gpu_serving_model_artifacts }}"
                    for task in tasks
                )


def test_loader_checks_model_task_provenance_for_all_artifacts():
    for role in ENGINE_ROLES:
        tasks = yaml.safe_load(
            ((REPO_ROOT / "roles" / role) / "tasks/load-registry.yml").read_text()
        )
        validation = next(
            task
            for task in tasks
            if task.get("name") == "Validate model artifact metadata"
        )
        conditions = validation["ansible.builtin.assert"]["that"]

        assert (
            "item.model_task is not defined or item.model_task | length > 0"
            in conditions
        )
        assert (
            "item.model_task_source is not defined or item.model_task_source in ['model_card', 'inferred']"
            in conditions
        )
        assert (
            "(item.model_task is defined) == (item.model_task_source is defined)"
            in conditions
        )
        assert (
            "item.model_size is not defined or item.model_task is defined" in conditions
        )
        assert validation["loop"] == f"{{{{ {role}_model_artifacts }}}}"


def test_benchmark_only_artifacts_can_name_external_evaluation_engines():
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.filters["difference"] = difference

    for role in ENGINE_ROLES:
        tasks = yaml.safe_load(
            ((REPO_ROOT / "roles" / role) / "tasks/load-registry.yml").read_text(
                encoding="utf-8"
            )
        )
        validation = next(
            task
            for task in tasks
            if task.get("name") == "Validate model artifact metadata"
        )
        conditions = validation["ansible.builtin.assert"]["that"]
        engine_guard = next(
            condition
            for condition in conditions
            if "item.engines | difference" in condition
        )

        allowed = env.compile_expression(engine_guard)
        assert allowed(item={"use": "benchmark-only", "engines": ["laya"]})
        assert not allowed(item={"use": "serving", "engines": ["laya"]})
        for engine in ("vllm", "vllm_container", "sglang", "strata"):
            assert allowed(item={"use": "serving", "engines": [engine]}), engine
