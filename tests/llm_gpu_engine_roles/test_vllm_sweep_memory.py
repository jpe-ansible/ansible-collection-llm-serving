"""Keep the prepared vLLM sweep under the card's memory budget."""

from __future__ import annotations

from pathlib import Path

import yaml
from test_engine_profiles import _vllm_profiles

REPO_ROOT = Path(__file__).resolve().parents[2]
TARGET_ACTIVE_VLLM_ARGS = {
    "max_model_len": 65536,
    "max_num_seqs": 8,
    "gpu_memory_utilization": 0.97,
    "linear_backend": "b12x",
}


def test_current_vllm_profiles_keep_their_context_and_slot_defaults():
    profiles = _vllm_profiles()
    assert profiles["flash-next-64k-8-fp8-mtp"]["max_num_seqs"] == 8
    assert (
        profiles["flash-next-64k-8-fp8-mtp"]["max_model_len"],
        profiles["flash-next-64k-8-fp8-mtp"]["kv_cache_dtype"],
    ) == (
        65536,
        "fp8",
    )
    assert (profiles["qwen36-35b-a3b"]["max_model_len"], profiles["qwen36-35b-a3b"]["max_num_seqs"]) == (
        32768,
        4,
    )
    assert {
        key: profiles["flash-next-64k-8-fp8-mtp"][key] for key in TARGET_ACTIVE_VLLM_ARGS
    } == TARGET_ACTIVE_VLLM_ARGS


def test_qwen4_primary_profile_uses_the_declared_shared_kv_pool():
    profile = yaml.safe_load(
        (REPO_ROOT / "roles/llm_gpu_serving" / "defaults/main/10-profiles.yml").read_text(
            encoding="utf-8"
        )
    )["llm_profiles"]["qwen4-35b-a3b-ud-q6-k-xl"]

    assert profile["enabled"] is True
    assert profile["engine"] == "llama_cpp"
    assert profile["max_num_seqs"] == 16
    assert profile["kv_total_tokens"] == 1_523_712
    assert profile["kv_total_tokens"] < profile["max_model_len"] * profile["max_num_seqs"]
