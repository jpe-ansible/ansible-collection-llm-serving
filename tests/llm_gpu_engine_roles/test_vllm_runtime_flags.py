"""Check that optional vLLM runtime settings render as their CLI flags."""

from __future__ import annotations

from test_engine_profiles import _exec_start, _profiles, _render


def test_qwen36_vllm_profile_renders_capacity_arguments():
    profile = _profiles()["qwen36-35b-a3b"]
    exec_start = _exec_start(_render("qwen36-35b-a3b", profile))

    assert "--scheduling-policy priority" in exec_start
    assert "--max-model-len 32768" in exec_start
    assert "--max-num-seqs 4" in exec_start
    assert '--override-generation-config \'{"max_new_tokens": 32768}\'' in exec_start
    assert "--gpu-memory-utilization 0.85" in exec_start
    assert "--kv-cache-dtype auto" in exec_start
    assert "--quantization" not in exec_start
