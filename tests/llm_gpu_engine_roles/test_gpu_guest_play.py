"""Check shared guest setup and engine-specific tool installation."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
NVIDIA_ROLE_ROOT = REPO_ROOT / "roles/nvidia_gpu_guest"
LLAMACPP_ROLE_ROOT = REPO_ROOT / "roles/llamacpp_serving"
VLLM_ROLE_ROOT = REPO_ROOT / "roles/vllm_serving"
SGLANG_ROLE_ROOT = REPO_ROOT / "roles/sglang_serving"
LLM_GPU_SERVING_ROLE_ROOT = REPO_ROOT / "roles/llm_gpu_serving"


def _load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk(item)


def test_engine_roles_exclude_docker_engine() -> None:
    assert "docker_engine" not in yaml.safe_dump(_load(LLAMACPP_ROLE_ROOT / "tasks/main.yml"))
    assert "docker_engine" not in yaml.safe_dump(_load(VLLM_ROLE_ROOT / "tasks/main.yml"))
    assert "docker_engine" not in yaml.safe_dump(_load(SGLANG_ROLE_ROOT / "tasks/main.yml"))
    assert "docker_engine" not in yaml.safe_dump(_load(REPO_ROOT / "roles/strata_serving" / "tasks/main.yml"))


def test_engine_roles_depend_on_the_shared_nvidia_guest_role() -> None:
    for role_root in (LLAMACPP_ROLE_ROOT, VLLM_ROLE_ROOT, SGLANG_ROLE_ROOT, REPO_ROOT / "roles/strata_serving"):
        includes = [
            task["ansible.builtin.include_role"]["name"]
            for task in _walk(_load(role_root / "tasks/main.yml"))
            if "ansible.builtin.include_role" in task
        ]
        assert includes == ["jpe_ansible.llm_serving.nvidia_gpu_guest", "jpe_ansible.llm_serving.nvidia_gpu_guest"]

    for role in ("laya_systemone", "llamacpp_serving", "sglang_serving", "strata_serving", "vllm_serving"):
        # The role's own defaults read nvidia_gpu_guest_* values; a private include leaves them undefined.
        install = _load(REPO_ROOT / f"roles/{role}/tasks/main.yml")[0]["ansible.builtin.include_role"]
        assert install == {"name": "jpe_ansible.llm_serving.nvidia_gpu_guest", "public": True}, role

    context = _load(NVIDIA_ROLE_ROOT / "defaults/main/10-engine-context.yml")
    assert "sglang_serving_engine" in context["nvidia_gpu_guest_engine"]
    assert "sglang_serving_profiles" in context["nvidia_gpu_guest_profiles"]
    assert "sglang_serving_active_profile" in context["nvidia_gpu_guest_active_profile"]


def test_legacy_gpu_serving_role_uses_the_shared_userspace_installer() -> None:
    tasks = _load(LLM_GPU_SERVING_ROLE_ROOT / "tasks/main.yml")
    includes = [
        task["ansible.builtin.include_role"]
        for task in tasks
        if task.get("name") == "Install NVIDIA userspace from the host module version"
    ]

    assert includes == [{"name": "jpe_ansible.llm_serving.nvidia_gpu_guest", "tasks_from": "install-nvidia-userspace.yml"}]


def test_campaign_tools_are_linked_onto_the_default_path_after_install() -> None:
    tasks = _load(VLLM_ROLE_ROOT / "tasks/install.yml")
    install = next(task for task in tasks if task.get("register") == "vllm_serving_install")
    link = next(task for task in tasks if task.get("ansible.builtin.file", {}).get("state") == "link")

    assert tasks.index(install) < tasks.index(link)
    assert link["ansible.builtin.file"]["dest"] == "/usr/local/bin/{{ item.name }}"
    assert {item["name"]: item["src"] for item in link["loop"]} == {
        "vllm": "{{ nvidia_gpu_guest_venv }}/bin/vllm",
        "hf": "{{ nvidia_gpu_guest_hf_bin }}",
    }
    for task in tasks:
        argv = task.get("ansible.builtin.command", {}).get("argv", [])
        assert not any("huggingface-hub" in arg or "huggingface_hub" in arg for arg in argv)
