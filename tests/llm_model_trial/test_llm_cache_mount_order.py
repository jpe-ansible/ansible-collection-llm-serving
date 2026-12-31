"""Cache mount guards lead model download and serving task paths."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _tasks(path: str) -> list[dict]:
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


def test_cache_mount_assertions_precede_writes() -> None:
    trial_prepare = _tasks("roles/llm_model_trial/tasks/prepare.yml")
    assert any(
        task.get("ansible.builtin.include_role", {}).get("name")
        == "jpe_ansible.llm_serving.nvidia_gpu_guest"
        and task["ansible.builtin.include_role"].get("tasks_from") == "assert-cache-mount.yml"
        for task in trial_prepare
    )
    trial_acquire = _tasks("roles/llm_model_trial/tasks/acquire-and-serve.yml")
    assert trial_acquire[0]["ansible.builtin.include_role"]["tasks_from"] == "assert-cache-mount.yml"
    for entrypoint in ("serve.yml", "serve-container.yml", "prestage-container.yml"):
        assert _tasks(f"roles/llm_model_trial/tasks/{entrypoint}")[0][
            "ansible.builtin.include_tasks"
        ] == "prepare.yml"

    llama_cpp_main = _tasks("roles/llama_cpp/tasks/main.yml")
    assert "ansible.builtin.assert" in llama_cpp_main[0]
    assert "models_cache_mount_path" in llama_cpp_main[0]["ansible.builtin.assert"]["fail_msg"]
    llama_cpp_defaults = yaml.safe_load(
        (ROOT / "roles/llama_cpp/defaults/main/00-core.yml").read_text(encoding="utf-8")
    )
    assert "container_models_cache_mount_path" in llama_cpp_defaults["llama_cpp_data_dir"]

    serving_main = _tasks("roles/llamacpp_serving/tasks/main.yml")
    assert serving_main[0]["ansible.builtin.include_role"]["name"] == (
        "jpe_ansible.llm_serving.nvidia_gpu_guest"
    )
    guest_main = _tasks("roles/nvidia_gpu_guest/tasks/main.yml")
    assert guest_main[0]["ansible.builtin.include_tasks"] == "assert-cache-mount.yml"
    cache_guard = _tasks("roles/nvidia_gpu_guest/tasks/assert-cache-mount.yml")
    assert "ansible.builtin.assert" in cache_guard[0]
    assert "models_cache_mount_path" in cache_guard[0]["ansible.builtin.assert"]["fail_msg"]
