from pathlib import Path

import yaml
from test_engine_profiles import LEGACY_ROOT, _exec_start
from test_legacy_vllm_sweep_profiles import _render_legacy

ROOT = Path(__file__).resolve().parents[2]


def test_moe1_shared_units_render_the_registered_cpu_offload_flags():
    profiles = yaml.safe_load((LEGACY_ROOT / "defaults/main/10-profiles.yml").read_text())["llm_profiles"]
    expected = {
        "moe1-qwen36-n14-s1": 14,
        "moe1-qwen36-n16-s2": 16,
        "moe1-bolt-n38-s1": 38,
        "moe1-bolt-n40-s2": 40,
    }
    for name, layers in expected.items():
        profile = profiles[name]
        command = _exec_start(_render_legacy(name, profile))
        command = " ".join(command.replace("\\\n", " ").split())
        assert profile["max_model_len"] == 66560
        assert f"--n-cpu-moe {layers}" in command
        assert "--cache-ram 1024" in command
        assert "--cache-type-k q8_0 --cache-type-v q8_0" in command
        assert "--mmproj" not in command


def test_fit_assertion_runs_before_cache_sync_and_profile_switch():
    roles = (
        "vllm_serving",
        "llamacpp_serving",
        "sglang_serving",
    )
    for role in roles:
        tasks = yaml.safe_load((ROOT / f"roles/{role}/tasks/activate.yml").read_text(encoding="utf-8"))
        names = [task.get("name", "") for task in tasks]
        assert names.index("Assert the active artifact fits the GPU and guest RAM budgets") < names.index(
            "Cache the active profile's registered model artifact"
        )
        assert names.index("Assert the active artifact fits the GPU and guest RAM budgets") < names.index(
            "Check profile service states and request a switch when they diverge"
        )
