from pathlib import Path

import yaml
from test_engine_profiles import _exec_start, _render

ROOT = Path(__file__).resolve().parents[2]
ROLES = ROOT / "roles"


def _yaml(path: Path):
    return yaml.safe_load(path.read_text())


def test_engine_roles_own_only_their_profiles_and_selectors():
    cases = (
        (
            "vllm_serving",
            "vllm",
            {
                "flash-next-64k-8-fp8-mtp",
                "qwen36-35b-a3b",
                "nemotron-super-1x8192",
                "nemotron-super-2x4096",
                "muse-glimmer-30b",
                "nemotron-lightning-30b-a3b",
                "nemotron-lightning-256k-8-fp8",
                "nemotron-lightning-1m-1-fp8",
                "nemotron-lightning-1m-2-fp8",
                "nemotron-super-vl-64k-8",
            },
        ),
        (
            "llamacpp_serving",
            "llama_cpp",
            {"small", "max", "glm-flash"},
        ),
        (
            "sglang_serving",
            "sglang",
            set(),
        ),
    )
    for role, engine, selected_profiles in cases:
        role_root = ROLES / role
        defaults = _yaml(role_root / "defaults/main/10-profiles.yml")
        if role == "vllm_serving":
            families = _yaml(role_root / "defaults/main/11-profile-families.yml")
            profiles = {
                **defaults["vllm_serving_profiles_core"],
                **families["vllm_serving_profiles_specialized"],
            }
        else:
            profiles = defaults[f"{role}_profiles"]

        assert "llm_gpu_active_profiles_by_engine" in defaults[f"{role}_active_profile"]
        assert selected_profiles <= set(profiles)
        assert {profile["engine"] for profile in profiles.values()} == {engine}
        assert defaults[f"{role}_engine"] == engine

        main_tasks = _yaml(role_root / "tasks/main.yml")
        assert any(
            task.get("ansible.builtin.include_role", {}).get("name") == "jpe_ansible.llm_serving.nvidia_gpu_guest"
            for task in main_tasks
        )

    legacy_profiles = _yaml(ROLES / "llm_gpu_serving/defaults/main/10-profiles.yml")["llm_profiles"]
    assert {"nemotron-bolt-64k-16", "nemotron-bolt-256k-24"} <= set(legacy_profiles)


def test_engine_installers_stay_separate_and_keep_shared_safety_tasks():
    for role, pins in {
        "vllm_serving": {
            "vllm=={{ vllm_serving_version }}",
            "flashinfer-jit-cache=={{ vllm_serving_flashinfer_version }}",
        },
        "sglang_serving": {"sglang=={{ sglang_serving_version }}"},
    }.items():
        installs = _yaml(ROLES / role / "tasks/install.yml")
        commands = [task["ansible.builtin.command"]["argv"] for task in installs if "ansible.builtin.command" in task]
        assert any(pins.issubset(argv) for argv in commands)
        assert all("llama-server" not in arg for argv in commands for arg in argv)
        if role == "sglang_serving":
            assert all("vllm" not in arg for argv in commands for arg in argv)

    llama_install = _yaml(ROLES / "llamacpp_serving/tasks/install.yml")
    assert any(
        task.get("ansible.builtin.find", {}).get("patterns") == "llama-server"
        for stage in llama_install[-1]["block"]
        for task in stage.get("block", [])
    )
    assert "vllm_serving_version" not in str(llama_install)

    profiles = _yaml(ROLES / "sglang_serving/defaults/main/10-profiles.yml")["sglang_serving_profiles"]
    name, profile = next(iter(profiles.items()))
    command = _exec_start(_render(name, profile))
    assert "python -m sglang.launch_server" in command
    assert "vllm serve" not in command and "llama-server" not in command

    for role in ("vllm_serving", "sglang_serving", "llamacpp_serving"):
        role_root = ROLES / role
        activate = _yaml(role_root / "tasks/activate.yml")
        assert any(
            task.get("ansible.builtin.include_role") == {
                "name": "jpe_ansible.llm_serving.nvidia_gpu_guest",
                "tasks_from": "cache-sync.yml",
            }
            for task in activate
        )
        assert (role_root / "tasks/health-check.yml").is_file()
        assert (role_root / "tasks/retire-disabled-profile.yml").is_file()
        assert (role_root / "handlers/main.yml").is_file()

    cache_sync = _yaml(ROLES / "nvidia_gpu_guest/tasks/cache-sync.yml")
    verify = next(task for task in cache_sync if task.get("register") == "nvidia_gpu_guest_cache_sync_local_verification")
    assert "verify-local-model-store.py" in verify["ansible.builtin.script"]["cmd"]
    assert any(
        "nvidia_gpu_guest_cache_sync_compute_apps.stdout | trim | length == 0"
        in task.get("ansible.builtin.assert", {}).get("that", [])
        for task in cache_sync
    )
