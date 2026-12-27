from test_engine_profiles import _exec_start, _profiles, _render


def test_serving_templates_enable_native_request_timing():
    profiles = _profiles()
    llama = _exec_start(_render("small", profiles["small"]))
    vllm = _exec_start(_render("qwen36-35b-a3b", profiles["qwen36-35b-a3b"]))
    assert llama.split().count("--log-jsonl") == 1
    assert "--enable-request-id-headers" in vllm
    assert "--enable-per-request-metrics" in vllm
    assert "--enable-prompt-tokens-details" in vllm
