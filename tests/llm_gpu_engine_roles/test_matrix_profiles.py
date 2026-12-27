"""Check requested speculative, context, and sampling profile dimensions."""

from test_engine_profiles import _vllm_profiles

VLLM_PROFILES = _vllm_profiles()


def test_vllm_candidate_context_and_parser_defaults():
    qwen36 = VLLM_PROFILES["qwen36-35b-a3b"]
    lightning = VLLM_PROFILES["nemotron-lightning-256k-8-fp8"]
    super_vl = VLLM_PROFILES["nemotron-super-vl-64k-8"]

    assert (qwen36["max_model_len"], qwen36["max_num_seqs"]) == (32768, 4)
    assert qwen36["kv_cache_dtype"] == "auto"
    assert (lightning["max_model_len"], lightning["max_num_seqs"]) == (200000, 8)
    assert lightning["reasoning_parser"] == "nemotron_v3"
    assert lightning["sampling_params"] == {"temperature": 1.0, "top_p": 0.95}
    assert (super_vl["max_model_len"], super_vl["max_num_seqs"]) == (65536, 8)
    assert super_vl["minimum_engine_version"] == "0.32.0"
