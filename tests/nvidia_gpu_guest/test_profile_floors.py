"""Check the per-profile serving floor schema against the shipped profiles."""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
ROLE_ROOT = REPO_ROOT / "roles/nvidia_gpu_guest"
VLLM_CONTAINER_DEFAULTS = REPO_ROOT / "roles/vllm_container_serving/defaults/main/10-profiles.yml"
PROFILE_DEFAULTS = {
    **yaml.safe_load((REPO_ROOT / "roles/llm_gpu_serving/defaults/main/10-profiles.yml").read_text())["llm_profiles"],
    **yaml.safe_load((REPO_ROOT / "roles/vllm_serving/defaults/main/10-profiles.yml").read_text())["vllm_serving_profiles_core"],
    **yaml.safe_load((REPO_ROOT / "roles/vllm_serving/defaults/main/11-profile-families.yml").read_text())["vllm_serving_profiles_specialized"],
    **yaml.safe_load((REPO_ROOT / "roles/llamacpp_serving/defaults/main/10-profiles.yml").read_text())["llamacpp_serving_profiles"],
    **yaml.safe_load(VLLM_CONTAINER_DEFAULTS.read_text())["vllm_container_serving_profiles_core"],
}
FLOOR_FIELDS = {
    "concurrency",
    "input_len",
    "output_len",
    "min_tok_s_per_agent",
    "max_ttft_p90_ms",
    "evidence",
}


def _floor_complete(floor: object) -> bool:
    if not isinstance(floor, dict) or not FLOOR_FIELDS <= floor.keys():
        return False
    numeric = ("concurrency", "input_len", "output_len", "min_tok_s_per_agent", "max_ttft_p90_ms")
    return all(float(floor[key]) > 0 for key in numeric) and bool(str(floor["evidence"]).strip())


def test_a_declared_floor_is_never_partial():
    for name, profile in PROFILE_DEFAULTS.items():
        if "floor" in profile:
            assert _floor_complete(profile["floor"]), name


def test_the_floor_checker_rejects_partial_and_empty_floors():
    full = dict.fromkeys(FLOOR_FIELDS, 1)
    full["evidence"] = "reference"
    assert _floor_complete(full)
    assert not _floor_complete({key: value for key, value in full.items() if key != "max_ttft_p90_ms"})
    assert not _floor_complete({**full, "evidence": " "})
    assert not _floor_complete({**full, "min_tok_s_per_agent": 0})
    assert not _floor_complete(None)


def test_the_role_assertion_names_the_same_floor_fields_as_the_schema():
    tasks = yaml.safe_load((ROLE_ROOT / "tasks/assert-profile-floors.yml").read_text())
    complete = next(task for task in tasks if task["name"].startswith("Assert every declared profile floor"))
    conditions = "\n".join(complete["ansible.builtin.assert"]["that"])
    assert all(field in conditions for field in FLOOR_FIELDS)
    load_tasks = yaml.safe_load((ROLE_ROOT / "tasks/load-registry.yml").read_text())
    assert any(task.get("ansible.builtin.include_tasks") == "assert-profile-floors.yml" for task in load_tasks)


def test_profile_floor_admission():
    result = subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "-c", "local", str(Path(__file__).with_name("test_floor_required_for_servable.yml"))],
        capture_output=True, text=True, timeout=30, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
