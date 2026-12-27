"""Check that engine roles own disjoint profiles and retain registry contracts."""

from __future__ import annotations

import json
from pathlib import Path

import jinja2
import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
NVIDIA_ROOT = REPO_ROOT / "roles/nvidia_gpu_guest"
VLLM_ROOT = REPO_ROOT / "roles/vllm_serving"
LLAMACPP_ROOT = REPO_ROOT / "roles/llamacpp_serving"
LEGACY_ROOT = REPO_ROOT / "roles/llm_gpu_serving"
REGISTRY_MODEL = {
    "upstream_model_id": "example/model",
    "artifact": {"hf_repo": "example/model", "gguf_file": "model.gguf", "quantization": "Q4_K_M"},
}


def _vllm_profiles() -> dict:
    core = yaml.safe_load((VLLM_ROOT / "defaults/main/10-profiles.yml").read_text(encoding="utf-8"))[
        "vllm_serving_profiles_core"
    ]
    families = yaml.safe_load(
        (VLLM_ROOT / "defaults/main/11-profile-families.yml").read_text(encoding="utf-8")
    )["vllm_serving_profiles_specialized"]
    return {**core, **families}


def _profiles() -> dict:
    vllm = _vllm_profiles()
    llamacpp = yaml.safe_load(
        (LLAMACPP_ROOT / "defaults/main/10-profiles.yml").read_text(encoding="utf-8")
    )["llamacpp_serving_profiles"]
    return {**vllm, **llamacpp}


def _comment_filter(text: str) -> str:
    return "\n".join(f"# {line}" if line else "#" for line in str(text).splitlines())


def _render(profile_name: str, profile: dict) -> str:
    engine = "llamacpp" if profile["engine"] == "llama_cpp" else profile["engine"]
    role_root = REPO_ROOT / "roles" / f"{engine}_serving"
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(role_root / "templates"),
        trim_blocks=True,
        lstrip_blocks=False,
        undefined=jinja2.StrictUndefined,
    )
    env.filters["comment"] = _comment_filter
    env.filters["mandatory"] = lambda value, message="": value
    env.filters["to_json"] = json.dumps
    env.filters["combine"] = lambda value, updates: {**value, **updates}
    resolved_profile = {
        **profile,
        "port": env.from_string(str(profile["port"])).render(
            nvidia_gpu_guest_api_port=10434,
            llm_gpu_serving_api_port=10434,
            llm_gpu_serving_co_resident_api_port=10435,
        ),
    }
    values = {
        "ansible_managed": "Managed by Ansible",
        "ansible_facts": {"default_ipv4": {"address": "LISTEN_ADDRESS"}},
        "nvidia_gpu_guest_user": "llm-gpu-serving",
        "nvidia_gpu_guest_group": "llm-gpu-serving",
        "nvidia_gpu_guest_data_dir": "/var/lib/llm-gpu-serving",
        "nvidia_gpu_guest_model_cache_path": "/cache/models",
        "nvidia_gpu_guest_venv": "/opt/llm-gpu-serving/venv",
        "nvidia_gpu_guest_cuda_home": "/usr/local/cuda-X.Y",
        "nvidia_gpu_guest_hf_home": "HF_CACHE_HOME",
        "nvidia_gpu_guest_listen_host": "LISTEN_ADDRESS",
        f"{engine}_serving_profile_name": profile_name,
        f"{engine}_serving_profile": resolved_profile,
        f"{engine}_serving_profile_registry_model": REGISTRY_MODEL,
        f"{engine}_serving_profile_model_dir": f"/cache/models/{REGISTRY_MODEL['artifact']['hf_repo']}",
        "nvidia_gpu_guest_artifacts_by_id": {},
        "llamacpp_serving_install_dir": "/opt/llm-gpu-serving/llama.cpp",
        "llamacpp_serving_server_bin": "/opt/llm-gpu-serving/llama.cpp/llama-server",
    }
    return env.get_template(f"{engine}-serving.service.j2").render(**values)


def _exec_start(unit: str) -> str:
    start = unit.split("ExecStart=", maxsplit=1)[1].split("[Install]", maxsplit=1)[0]
    return " ".join(line.strip() for line in start.strip().split("\\\n"))


def test_named_profiles_carry_the_serving_contract():
    profiles = _profiles()
    assert {"small", "flash-next-64k-8-fp8-mtp", "max", "glm-flash"} <= set(profiles)
    common = {"engine", "max_model_len", "max_num_seqs", "port"}
    vllm_only = {
        "linear_backend",
        "moe_backend",
        "gpu_memory_utilization",
        "enable_auto_tool_choice",
        "tool_call_parser",
        "reasoning_parser",
    }
    assert all(common <= profile.keys() for profile in profiles.values())
    assert all(
        vllm_only <= profile.keys() for profile in profiles.values() if profile["engine"] == "vllm"
    )
    assert {name: profiles[name]["engine"] for name in ("small", "flash-next-64k-8-fp8-mtp", "max", "glm-flash")} == {
        "small": "llama_cpp",
        "flash-next-64k-8-fp8-mtp": "vllm",
        "max": "llama_cpp",
        "glm-flash": "llama_cpp",
    }
    assert any(name.startswith("flash-next-") for name in profiles)
    assert profiles["flash-next-64k-8-fp8-mtp"]["enabled"] is False
    assert all(
        profile["enabled"] is False
        for name, profile in profiles.items()
        if name.startswith("flash-next-")
    )
    assert all("artifact_id" not in profile and "quant" not in profile for profile in profiles.values())
    assert all("model_id" not in profile and "served_model_name" not in profile for profile in profiles.values())
    assert [profiles[name]["max_num_seqs"] for name in ("flash-next-64k-8-fp8-mtp", "small", "max")] == [8, 4, 1]


def test_registry_artifact_engine_check_uses_the_runtime_profile():
    tasks = yaml.safe_load((NVIDIA_ROOT / "tasks/load-registry.yml").read_text(encoding="utf-8"))
    check = next(
        task
        for task in tasks
        if task["name"] == "Assert each serving profile resolves to exactly one artifact"
    )
    condition = check["ansible.builtin.assert"]["that"][-1]

    assert "nvidia_gpu_guest_profiles[item.key].engine" in condition


@pytest.mark.parametrize(
    ("name", "profile"),
    [(name, profile) for name, profile in _vllm_profiles().items() if profile.get("enabled", True)],
)
def test_each_vllm_profile_renders_its_runtime_flags(name, profile):
    assert profile["engine"] == "vllm"
    exec_start = _exec_start(_render(name, profile))
    assert "/bin/vllm serve " in exec_start
    assert "llama-server" not in exec_start
    assert "--port 10434" in exec_start
    assert "--scheduling-policy priority" in exec_start
    assert f"--max-model-len {profile['max_model_len']}" in exec_start
    assert f"--max-num-seqs {profile['max_num_seqs']}" in exec_start
    assert f"--gpu-memory-utilization {profile['gpu_memory_utilization']}" in exec_start
    assert "--enable-auto-tool-choice" in exec_start
    assert f"--tool-call-parser {profile['tool_call_parser']}" in exec_start
    assert f"--reasoning-parser {profile['reasoning_parser']}" in exec_start
    if "kv_cache_dtype" in profile:
        assert f"--kv-cache-dtype {profile['kv_cache_dtype']}" in exec_start
    assert "{{" not in exec_start
    if "quantization" in profile:
        assert f"--quantization {profile['quantization']}" in exec_start
    if "speculative_config" in profile:
        rendered = json.loads(exec_start.split("--speculative-config '", 1)[1].split("'", 1)[0])
        assert all(rendered.get(key) == value for key, value in profile["speculative_config"].items())
    if "engram_config" in profile:
        assert f"--engram-config '{json.dumps(profile['engram_config'])}'" in exec_start
    if profile.get("enable_flashinfer_autotune") is False:
        assert "--no-enable-flashinfer-autotune" in exec_start


def test_only_enabled_profiles_are_rendered_and_checked_by_the_role():
    for role_root in (VLLM_ROOT, REPO_ROOT / "roles/sglang_serving", LLAMACPP_ROOT):
        render_tasks = yaml.safe_load((role_root / "tasks/render-units.yml").read_text(encoding="utf-8"))
        main_tasks = yaml.safe_load((role_root / "tasks/main.yml").read_text(encoding="utf-8"))
        activate_tasks = yaml.safe_load((role_root / "tasks/activate.yml").read_text(encoding="utf-8"))
        validation_tasks = yaml.safe_load((role_root / "tasks/validate-profiles.yml").read_text(encoding="utf-8"))
        render_unit = next(task for task in render_tasks if task.get("name", "").startswith("Render one systemd"))
        profile_validation = next(
            task for task in validation_tasks if task.get("name") == "Validate every GPU serving profile"
        )
        profile_state = next(task for task in activate_tasks if task.get("name", "").startswith("Check profile service states"))
        retire = next(task for task in activate_tasks if task.get("name", "").startswith("Retire units for disabled"))
        assert any(task.get("ansible.builtin.include_tasks") == "validate-profiles.yml" for task in main_tasks)
        assert render_unit["when"] == "item.value.enabled | default(true)"
        assert "notify" not in render_unit
        restart = next(task for task in render_tasks if "notify" in task)
        assert "active_profile" in restart["when"]
        assert profile_validation["when"] == "item.value.enabled | default(true)"
        assert profile_state["when"] == "item.value.enabled | default(true)"
        assert "not (item.value.enabled | default(true))" in retire["when"]
        retire_tasks = yaml.safe_load((role_root / "tasks/retire-disabled-profile.yml").read_text(encoding="utf-8"))
        assert any(task.get("ansible.builtin.systemd", {}).get("state") == "stopped" for task in retire_tasks)
        assert any(task.get("ansible.builtin.file", {}).get("state") == "absent" for task in retire_tasks)
