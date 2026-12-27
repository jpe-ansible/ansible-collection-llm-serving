"""Check the llama_cpp engine path: GGUF profiles render a llama-server unit from profile and registry fields."""

from __future__ import annotations

import yaml
from llm_gpu_engine_roles.test_engine_profiles import (
    LLAMACPP_ROOT,
    REGISTRY_MODEL,
    _exec_start,
    _profiles,
    _render,
)

LLAMA_BIN = "/opt/llm-gpu-serving/llama.cpp/llama-server"


def _llama_profiles() -> dict:
    return {name: profile for name, profile in _profiles().items() if profile["engine"] == "llama_cpp"}


def test_every_registered_gguf_profile_renders_a_llama_server_command_from_profile_and_registry_fields():
    profiles = _llama_profiles()
    assert set(profiles) == {
        "small", "max", "glm-flash",
        "flash-next-gguf", "flash-next-gguf-262k-1", "flash-next-gguf-262k-2",
    }
    for name in ("small", "max", "glm-flash"):
        profile = profiles[name]
        unit = _render(name, profile)
        exec_start = _exec_start(unit)
        artifact = REGISTRY_MODEL["artifact"]
        assert exec_start.startswith(LLAMA_BIN + " --model ")
        assert f"--model /cache/models/{artifact['hf_repo']}/{artifact['gguf_file']}" in exec_start
        assert f"--alias {REGISTRY_MODEL['upstream_model_id']}" in exec_start
        assert "--host LISTEN_ADDRESS" in exec_start
        assert "--port 10434" in exec_start
        assert f"--parallel {profile['max_num_seqs']}" in exec_start
        assert f"--n-gpu-layers {profile['gpu_layers']}" in exec_start
        assert "--flash-attn on" in exec_start
        assert exec_start.endswith("--jinja")
        assert "vllm" not in exec_start
        if name == "small":
            assert "--parallel 4" in exec_start
            assert "--n-gpu-layers 99" in exec_start
            assert "--tool-call-parser" not in exec_start
        if "kv_cache_dtype" in profile:
            assert f"--cache-type-k {profile['kv_cache_dtype']}" in exec_start
            assert f"--cache-type-v {profile['kv_cache_dtype']}" in exec_start
        else:
            assert "--cache-type-k" not in exec_start
        assert "{{" not in unit
        assert "Environment=LD_LIBRARY_PATH=/opt/llm-gpu-serving/llama.cpp" in unit
        assert "[Install]\nWantedBy=multi-user.target" in unit


def test_total_context_is_per_agent_context_times_parallel_slots():
    profiles = _llama_profiles()
    contexts = {}
    for name in ("small", "max", "glm-flash"):
        profile = profiles[name]
        command = _exec_start(_render(name, profile))
        contexts[name] = int(command.split("--ctx-size ")[1].split()[0])
        assert contexts[name] == profile["max_model_len"] * profile["max_num_seqs"]
    assert contexts["small"] == 32768
    assert contexts["max"] == 131072


def test_optional_profile_fields_become_flags():
    profile = {**_llama_profiles()["small"], "kv_cache_dtype": "q8_0", "reasoning_format": "none"}
    exec_start = _exec_start(_render("small", profile))
    assert "--cache-type-k q8_0 --cache-type-v q8_0" in exec_start
    assert "--reasoning-format none" in exec_start
    assert "--flash-attn on" in exec_start
    off = _exec_start(_render("small", {**profile, "flash_attention": False}))
    assert "--flash-attn" not in off
    extra = _exec_start(_render("max", _llama_profiles()["max"]))
    assert "-lm mmap -lzm on" in extra


def test_role_validation_requires_a_literal_gguf_file_for_llama_cpp_profiles():
    main_tasks = yaml.safe_load((LLAMACPP_ROOT / "tasks/main.yml").read_text(encoding="utf-8"))
    validation_tasks = yaml.safe_load((LLAMACPP_ROOT / "tasks/validate-profiles.yml").read_text(encoding="utf-8"))
    validation = next(task for task in validation_tasks if task.get("name") == "Validate every GPU serving profile")
    assert any(task.get("ansible.builtin.include_tasks") == "validate-profiles.yml" for task in main_tasks)
    conditions = "\n".join(validation["ansible.builtin.assert"]["that"])
    assert "artifact.gguf_file" in conditions
    assert "artifact.format == 'GGUF'" in conditions
