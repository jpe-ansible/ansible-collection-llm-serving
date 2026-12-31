"""Check pinned model-store contracts and cache safety across both engine roles."""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SHARED_ROOT = REPO_ROOT / "roles/nvidia_gpu_guest"
ENGINE_ROOTS = {
    "vllm": REPO_ROOT / "roles/vllm_serving",
    "llama_cpp": REPO_ROOT / "roles/llamacpp_serving",
}
LOCAL_VERIFIER = SHARED_ROOT / "files/verify-local-model-store.py"


def test_model_store_downloads_pinned_artifacts_then_pulls_from_origin():
    registry_tasks = yaml.safe_load((SHARED_ROOT / "tasks/load-registry.yml").read_text(encoding="utf-8"))
    cache_tasks = yaml.safe_load((SHARED_ROOT / "tasks/cache-sync.yml").read_text(encoding="utf-8"))
    verify_tasks = yaml.safe_load(
        (SHARED_ROOT / "tasks/verify-model-store-origin-repo.yml").read_text(encoding="utf-8")
    )
    preview = next(
        task
        for task in cache_tasks
        if task.get("name", "").startswith("Preview each registered artifact")
    )
    download = next(
        task
        for task in cache_tasks
        if task.get("name", "").startswith("Download only the registered pinned artifact")
    )
    pull = next(
        task
        for task in cache_tasks
        if task.get("name", "").startswith("Copy the registered artifact from the shared origin")
    )
    verify_local = next(
        task
        for task in cache_tasks
        if task.get("name", "").startswith("Verify local files against pinned download sidecars")
    )
    notify = next(task for task in cache_tasks if task.get("name", "").startswith("Notify serving handlers"))

    assert any(task.get("name") == "Assert each serving profile resolves to exactly one artifact" for task in registry_tasks)
    for engine, role_root in ENGINE_ROOTS.items():
        main_tasks = yaml.safe_load((role_root / "tasks/main.yml").read_text(encoding="utf-8"))
        activation_tasks = yaml.safe_load((role_root / "tasks/activate.yml").read_text(encoding="utf-8"))
        validation_tasks = yaml.safe_load((role_root / "tasks/validate-profiles.yml").read_text(encoding="utf-8"))
        prefix = "vllm_serving" if engine == "vllm" else "llamacpp_serving"
        include = next(
            task
            for task in activation_tasks
            if task.get("name", "").startswith("Cache the active profile")
        )
        validate = next(
            task
            for task in validation_tasks
            if task.get("name", "").startswith("Validate the active GPU serving profile")
        )

        assert any(
            task.get("ansible.builtin.include_role", {}).get("tasks_from") == "load-registry.yml"
            for task in main_tasks
        )
        assert include["ansible.builtin.include_role"] == {
            "name": "jpe_ansible.llm_serving.nvidia_gpu_guest",
            "tasks_from": "cache-sync.yml",
        }
        assert include["loop_control"]["loop_var"] == f"{prefix}_cache_sync_artifact_id"
        assert f"{prefix}_active_artifact.required_artifact_ids" in include["loop"]
        assert f"{prefix}_active_profile" in yaml.safe_dump(validate)
        assert "nvidia_gpu_guest_model_origin_mount_path" not in str(validate)

    assert "nvidia_gpu_guest_cache_sync_artifact.required_artifact_ids" not in str(registry_tasks)
    assert "nvidia_gpu_guest_cache_sync_artifact.hf_repo" in preview["ansible.builtin.command"]["argv"]
    assert "nvidia_gpu_guest_cache_sync_artifact.revision" in preview["ansible.builtin.command"]["argv"]
    assert "nvidia_gpu_guest_cache_sync_artifact.include_globs" in preview["loop"]
    assert "--dry-run" in preview["ansible.builtin.command"]["argv"]
    assert preview["changed_when"] is False
    assert "nvidia_gpu_guest_cache_sync_artifact.hf_repo" in download["ansible.builtin.command"]["argv"]
    assert "nvidia_gpu_guest_cache_sync_artifact.revision" in download["ansible.builtin.command"]["argv"]
    assert "nvidia_gpu_guest_cache_sync_download_directory" in download["ansible.builtin.command"]["argv"]
    assert "nvidia_gpu_guest_cache_sync_download_directory" in preview["ansible.builtin.command"]["argv"]
    assert "nvidia_gpu_guest_cache_sync_previews.results[ansible_loop.index0]" in download["changed_when"]
    assert download["become_user"] == "{{ nvidia_gpu_guest_user }}"
    assert download["loop"] == "{{ nvidia_gpu_guest_cache_sync_artifact.include_globs }}"
    assert "--local-dir" in download["ansible.builtin.command"]["argv"]
    assert "not nvidia_gpu_guest_model_origin_mount_read_only" in str(
        next(task for task in cache_tasks if task.get("name", "").startswith("Assert the requested artifact"))["ansible.builtin.assert"]["that"]
    )
    assert "nvidia-smi" in str(
        next(task for task in cache_tasks if task.get("name", "").startswith("Read compute applications"))["ansible.builtin.command"]["argv"]
    )
    assert "stdout | trim | length == 0" in str(
        next(task for task in cache_tasks if task.get("name", "").startswith("Require an idle GPU"))["ansible.builtin.assert"]["that"]
    )
    assert pull["ansible.builtin.copy"]["remote_src"] is True
    assert "nvidia_gpu_guest_cache_sync_origin_directory" in pull["ansible.builtin.copy"]["src"]
    assert "nvidia_gpu_guest_cache_sync_local_directory" in pull["ansible.builtin.copy"]["dest"]
    assert "verify-local-model-store.py" in verify_local["ansible.builtin.script"]["cmd"]
    assert "--revision" in verify_local["ansible.builtin.script"]["cmd"]
    assert "--mode" not in verify_local["ansible.builtin.script"]["cmd"]
    assert "--repo-id" not in verify_local["ansible.builtin.script"]["cmd"]
    assert verify_local["changed_when"] is False
    assert cache_tasks.index(download) < cache_tasks.index(verify_local)
    assert cache_tasks.index(pull) < cache_tasks.index(verify_local)
    verify_origin = next(
        task
        for task in verify_tasks
        if task.get("name", "").startswith("Verify pinned model-store files")
    )
    assert "verify-local-model-store.py" in verify_origin["ansible.builtin.script"]["cmd"]
    assert "--mode" not in verify_origin["ansible.builtin.script"]["cmd"]
    assert verify_origin["changed_when"] is False
    assert any(
        task.get("name", "").startswith("Require a pinned registered artifact") for task in verify_tasks
    )
    for path in (
        SHARED_ROOT / "tasks/cache-sync.yml",
        REPO_ROOT / "roles/llm_gpu_serving" / "tasks/cache-sync.yml",
        SHARED_ROOT / "tasks/verify-model-store-origin-repo.yml",
    ):
        assert "cache\n      - verify" not in path.read_text(encoding="utf-8")
    assert "list_repo_tree" not in LOCAL_VERIFIER.read_text(encoding="utf-8")
    assert "notify" not in download
    assert notify["when"] == [
        "not ansible_check_mode",
        "(nvidia_gpu_guest_cache_sync_mode | default('pull')) == 'pull'",
        "nvidia_gpu_guest_cache_sync_notify_service | default(false) | bool",
        "nvidia_gpu_guest_cache_sync_copy.changed | default(false)",
    ]
    assert notify["notify"] == [
        "Stop every other GPU serving profile before switching",
        "Start the active GPU serving profile",
    ]
    assert "rsync" not in (SHARED_ROOT / "tasks/cache-sync.yml").read_text(encoding="utf-8")


def test_profile_switch_clears_only_its_own_gpu_work_before_downloading():
    cache_tasks = yaml.safe_load((SHARED_ROOT / "tasks/cache-sync.yml").read_text(encoding="utf-8"))
    names = [task.get("name", "") for task in cache_tasks]
    stop_index = names.index("Stop this role's serving units before a profile switch downloads an artifact")
    guard_index = names.index("Require an idle GPU before downloading a registered artifact")
    stop = cache_tasks[stop_index]
    assert stop_index < guard_index
    assert "nvidia_gpu_guest_cache_sync_notify_service | default(false) | bool" in stop["when"]
    assert stop["notify"] == "Start the active GPU serving profile"
    assert "{{ nvidia_gpu_guest_profiles | dict2items }}" == stop["loop"]
    assert "nvidia_gpu_guest_cache_sync_notify_service" in (
        SHARED_ROOT / "defaults/main/10-engine-context.yml"
    ).read_text(encoding="utf-8")


def test_cache_sync_and_release_proxy_with_local_inputs():
    result = subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "-c", "local", "-e", "ansible_become=false",
         # The scratch cache shares the filesystem of root here.
         "-e", '{"nvidia_gpu_guest_root_stat": {"stat": {"dev": -1}}}',
         "tests/llamacpp_release/verify_inventory_proxy.yml", "tests/nvidia_gpu_guest/test_cache_only_sync.yml"],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=120, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
