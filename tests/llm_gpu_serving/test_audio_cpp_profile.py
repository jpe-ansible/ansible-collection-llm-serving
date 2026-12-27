"""Verify the co-resident speech service and its health checks."""

from __future__ import annotations

import ast
from pathlib import Path

import jinja2
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load(path: str):
    return yaml.safe_load((REPO_ROOT / path).read_text(encoding="utf-8"))


def test_unknown_gpu_engine_is_rejected_by_profile_validation():
    tasks = _load("roles/llm_gpu_serving/tasks/validate-profiles.yml")
    task = next(task for task in tasks if task.get("name") == "Validate every GPU serving profile")
    engine_check = task["ansible.builtin.assert"]["that"][0]
    rendered = jinja2.Template("{{ " + engine_check + " }}").render(
        item={"value": {"engine": "unknown_engine"}}
    )

    assert rendered == "False"


def test_co_resident_entry_point_never_touches_the_llama_cpp_server():
    tasks = _load("roles/llm_gpu_serving/tasks/co-resident.yml")
    cache_sync = next(task for task in tasks if "cache-sync-profile-artifacts.yml" in str(task))

    wrapper = _load("roles/llm_gpu_serving/tasks/cache-sync-profile-artifacts.yml")[0]
    notify = jinja2.Template(wrapper["vars"]["llm_gpu_serving_cache_sync_notify_service"])
    active_unit = next(task for task in tasks if task.get("name", "").startswith("Keep this role's unit"))

    assert not any("notify" in task for task in tasks)
    # The wrapper's own include vars win over the caller's, so the caller's flag must reach it.
    assert cache_sync["vars"]["llm_gpu_serving_cache_sync_profile_notify"] is False
    assert notify.render(llm_gpu_serving_cache_sync_profile_notify=False) == "False"
    assert notify.render() == "True"
    assert active_unit["ansible.builtin.systemd"]["state"] == "stopped"
    assert active_unit["ansible.builtin.systemd"]["enabled"] is False
    assert active_unit["ansible.builtin.systemd"]["name"].endswith("-{{ llm_active_profile }}.service")
    assert all(
        task["loop"] == "{{ llm_gpu_serving_co_resident_profiles }}"
        for task in tasks
        if "loop" in task and "ansible.builtin.stat" not in task
    )


def test_co_resident_path_grants_the_serving_user_nvidia_device_access_and_restarts_on_change():
    tasks = _load("roles/llm_gpu_serving/tasks/co-resident.yml")
    nodes = next(task for task in tasks if "ansible.builtin.stat" in task)
    groups = next(task for task in tasks if "ansible.builtin.user" in task)
    start = next(task for task in tasks if task.get("name", "").startswith("Start each co-resident unit"))
    render = jinja2.Template(groups["ansible.builtin.user"]["groups"])
    results = [
        {"stat": {"exists": True, "gr_name": "video"}},
        {"stat": {"exists": True, "gr_name": "root"}},
        {"stat": {"exists": False}},
    ]

    assert "/dev/nvidiactl" in nodes["loop"] and "/dev/nvidia-uvm" in nodes["loop"]
    assert groups["ansible.builtin.user"]["append"] is True
    assert render.render(llm_gpu_serving_co_resident_gpu_nodes={"results": results}).strip() == "['video']"
    assert "llm_gpu_serving_co_resident_gpu_groups is changed" in start["ansible.builtin.systemd"]["state"]


def test_co_resident_health_check_synthesizes_speech_on_audio_cpp_profiles():
    block = _load("roles/llm_gpu_serving/tasks/health-check-co-resident.yml")[0]
    synth = next(task for task in block["block"] if task.get("name", "").startswith("Synthesize"))
    pick = jinja2.Template(synth["vars"]["llm_gpu_serving_co_resident_tts_models"])
    registry = {"speech": {"audio_cpp_models": [{"id": "asr-repo", "task": "asr"}, {"id": "tts-repo", "task": "tts"}]}}

    assert synth["ansible.builtin.uri"]["url"].strip().endswith("'/v1/audio/speech' }}")
    assert synth["ansible.builtin.uri"]["status_code"] == 200
    assert pick.render(item="speech", llm_gpu_serving_registry_by_profile=registry).strip() == "['tts-repo']"
    assert "llm_gpu_serving_profiles[item].engine == 'audio_cpp'" in synth["when"]


def test_co_resident_health_failure_reads_each_unit_status_and_journal():
    from ansible.plugins.filter.core import FilterModule
    from ansible.plugins.filter.mathstuff import FilterModule as MathFilters

    block = _load("roles/llm_gpu_serving/tasks/health-check-co-resident.yml")[0]
    read = block["rescue"][0]
    env = jinja2.Environment()
    env.filters.update(FilterModule().filters())
    env.filters.update(MathFilters().filters())
    items = ast.literal_eval(
        env.from_string(read["loop"]).render(
            llm_gpu_serving_co_resident_profiles=["speech"], llm_gpu_serving_health_journal_lines=80
        )
    )
    argvs = [
        env.from_string(read["ansible.builtin.command"]["argv"]).render(
            item=item, llm_gpu_serving_unit_prefix="llm-gpu-serving"
        )
        for item in items
    ]

    assert argvs == [
        "['systemctl', 'status', 'llm-gpu-serving-speech.service', '--no-pager']",
        "['journalctl', '-u', 'llm-gpu-serving-speech.service', '--no-pager', '-n', '80']",
    ]
    assert block["rescue"][-1]["ansible.builtin.fail"]


def test_audio_cpp_uses_the_portable_vulkan_build_and_its_loader():
    # audio.cpp publishes no general Linux CUDA build; its Vulkan backend uses the NVIDIA ICD.
    tasks = _load("roles/llm_gpu_serving/tasks/inspect-install-engine-assets.yml")
    loader = next(task for task in tasks if task.get("ansible.builtin.apt", {}).get("name") == "libvulkan1")
    defaults = _load("roles/llm_gpu_serving/defaults/main/00-core.yml")
    config = (REPO_ROOT / "roles/llm_gpu_serving" / "templates/audio-cpp-server.json.j2").read_text(encoding="utf-8")

    assert loader["when"] == "'audio_cpp' in llm_gpu_serving_selected_engines"
    assert defaults["llm_gpu_serving_audio_cpp_server_asset_name"].strip().endswith(
        "-bin-ubuntu-x64-vulkan-portable.tar.gz"
    )
    assert defaults["llm_gpu_serving_audio_cpp_backend"] == "vulkan"
    assert "llm_gpu_serving_audio_cpp_runtime_asset_name" not in defaults
    assert '"backend": {{ llm_gpu_serving_audio_cpp_backend | to_json }}' in config
    assert not any(task.get("ansible.builtin.apt", {}).get("name") == "libnccl2" for task in tasks)


def test_co_resident_audio_cpp_reinstall_restarts_only_its_own_units():
    install = _load("roles/llm_gpu_serving/tasks/install-audio-cpp-release.yml")[0]["block"][1]["block"]
    copy = next(task for task in install if task.get("register") == "llm_gpu_serving_audio_cpp_install")
    queue = next(task for task in install if "notify" in task)
    co_resident = _load("roles/llm_gpu_serving/tasks/co-resident.yml")
    include = next(task for task in co_resident if "inspect-install-engine-assets.yml" in str(task))
    start = next(task for task in co_resident if task.get("name", "").startswith("Start each co-resident unit"))

    assert "notify" not in copy
    assert queue["when"] == "llm_gpu_serving_audio_cpp_install_notify | default(true) | bool"
    assert "Start the active GPU serving profile" in queue["notify"]
    assert include["vars"]["llm_gpu_serving_audio_cpp_install_notify"] is False
    assert "(llm_gpu_serving_audio_cpp_install | default({})) is changed" in start["ansible.builtin.systemd"]["state"]


def test_co_resident_port_follows_the_primary_port():
    core = _load("roles/llm_gpu_serving/defaults/main/00-core.yml")

    assert core["llm_gpu_serving_co_resident_api_port"] == "{{ llm_gpu_serving_api_port | int + 1 }}"
