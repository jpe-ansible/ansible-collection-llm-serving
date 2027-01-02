"""Render and profile contract tests for the vllm_container_serving role."""

from __future__ import annotations

import json
from ipaddress import IPv4Address
from pathlib import Path
from socket import INADDR_ANY

import jinja2
import pytest
import yaml
from ansible_collections.jpe_ansible.llm_serving.plugins.filter.compaction_tokens import (
    compaction_tokens,
)
from ansible_collections.jpe_ansible.llm_serving.plugins.filter.parallel_width import (
    parallel_width,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
ROLE_ROOT = REPO_ROOT / "roles/vllm_container_serving"
WIDTH_FILTER = "jpe_ansible.llm_serving.llm_parallel_width"
REGISTRY_PROFILE = {"upstream_model_id": "example/model", "served_model_ids": ["example/client", "example/model"]}


def _load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _render_default_profile(port: int = 8000) -> str:
    engine_defaults = _load_yaml(ROLE_ROOT / "defaults/main/00-engine.yml")
    profiles_defaults = _load_yaml(ROLE_ROOT / "defaults/main/10-profiles.yml")
    families_defaults = _load_yaml(ROLE_ROOT / "defaults/main/11-profile-families.yml")

    env = jinja2.Environment(keep_trailing_newline=True, trim_blocks=True)
    env.filters[WIDTH_FILTER] = parallel_width
    env.filters["to_json"] = json.dumps
    env.filters["combine"] = lambda value, updates: {**value, **updates}

    context = {
        **engine_defaults,
        **profiles_defaults,
        **families_defaults,
        "ansible_facts": {"default_ipv4": {"address": "LISTEN_ADDRESS"}},
        "container_models_cache_mount_path": "/var/cache",
        "tofu_data": {"constants": {"service_ports": {"llm_fast_api": port}}},
        "llm_active_profile": "qwen4-35b-a3b-fp8-vllm-container",
        "llm_gpu_active_profiles_by_engine": {
            "vllm_container": "qwen4-35b-a3b-fp8-vllm-container"
        },
        "nvidia_gpu_guest_registry_by_profile": {"qwen4-35b-a3b-fp8-vllm-container": REGISTRY_PROFILE},
    }

    # Resolve Jinja2 expressions in defaults iteratively.
    def resolve(value):
        if isinstance(value, str) and "{{" in value:
            stripped = value.strip()
            if stripped.startswith("{{") and stripped.endswith("}}") and stripped.count("{{") == 1:
                return env.compile_expression(stripped[2:-2].strip())(context)
            return env.from_string(value).render(context)
        if isinstance(value, dict):
            return {k: resolve(v) for k, v in value.items()}
        if isinstance(value, list):
            return [resolve(v) for v in value]
        return value

    context["vllm_container_serving_active_profile"] = resolve(
        context["vllm_container_serving_active_profile"]
    )
    for _pass in range(3):
        for key in list(context):
            context[key] = resolve(context[key])

    profile = context["vllm_container_serving_profiles_core"]["qwen4-35b-a3b-fp8-vllm-container"]
    template = env.from_string((ROLE_ROOT / "templates/vllm-container.container.j2").read_text(encoding="utf-8"))
    return template.render(vllm_container_serving_profile=profile)


def test_qwen4_vllm_container_profile_declares_expected_serving_figures() -> None:
    profiles = _load_yaml(ROLE_ROOT / "defaults/main/10-profiles.yml")["vllm_container_serving_profiles_core"]
    qwen4 = profiles["qwen4-35b-a3b-fp8-vllm-container"]

    assert qwen4["enabled"] is True
    assert qwen4["engine"] == "vllm_container"
    assert qwen4["max_model_len"] == 524288


@pytest.mark.parametrize("cache, context, fraction, ceiling, width", [
    (7014279, 524288, 0.5, 20, 20),
    (7014279, 1048576, 0.5, 20, 13),
    (7014279, 524288, 0.5, 64, 26),
])
def test_the_width_is_the_largest_the_cache_and_the_ceiling_allow(cache, context, fraction, ceiling, width) -> None:
    env = jinja2.Environment()
    env.filters[WIDTH_FILTER] = parallel_width
    tasks = _load_yaml(ROLE_ROOT / "tasks/validate-profiles.yml")
    check = env.compile_expression(next(c for c in tasks[1]["ansible.builtin.assert"]["that"] if WIDTH_FILTER in c))
    profile = {"kv_cache_tokens": cache, "max_model_len": context}

    def width_of(**written) -> int:
        item = {"value": {**profile, **written}}
        assert check(item=item, llm_session_compaction_fraction=fraction, llm_parallel_width_ceiling=ceiling)
        return env.compile_expression(f"item.value | {WIDTH_FILTER}")(
            item=item, llm_session_compaction_fraction=fraction, llm_parallel_width_ceiling=ceiling)

    assert width_of() == width_of(max_num_seqs=width) == width
    with pytest.raises(ValueError):
        width_of(max_num_seqs=width + 1)


@pytest.mark.parametrize("play, tokens", [({}, 258048), ({"llm_session_compaction_fraction": 0.25}, 129024)])
def test_a_session_is_compacted_at_the_share_of_the_play(play, tokens) -> None:
    assert compaction_tokens(play, 516096.0) == tokens


def test_quadlet_template_renders_expected_qwen4_unit() -> None:
    port = 8000
    registry_profile = REGISTRY_PROFILE
    model_dir = f"/var/cache/models/{registry_profile['upstream_model_id']}"
    rendered = _render_default_profile(port=port)
    served_model_names = " ".join(registry_profile["served_model_ids"])

    expected = f"""[Unit]
Description=vLLM serving {registry_profile['served_model_ids'][0]}
After=network-online.target
Conflicts=llm-gpu-serving-qwen4-35b-a3b-ud-q6-k-xl.service

[Container]
ContainerName=vllm-qwen4
Image=docker.io/vllm/vllm-openai@sha256:63a160daa7b2c7eac713d2097c6d84d52d4ccf9a935788acdd610a563d39d286
AddDevice=nvidia.com/gpu=all
Network=host
PodmanArgs=--ipc=host
Volume={model_dir}:/model:ro
Environment=VLLM_USE_RUST_FRONTEND=1
Environment=HF_HUB_OFFLINE=1
Exec=/model --host {IPv4Address(INADDR_ANY)} --port {port} --served-model-name {served_model_names} --trust-remote-code \
--enable-prefix-caching --max-model-len 524288 --max-num-seqs 20 --override-generation-config '{{"max_new_tokens":32768}}' \
--max-num-batched-tokens 8192 \
--gpu-memory-utilization 0.95 --scheduling-policy priority \
--kv-cache-dtype nvfp4 --attention-config.indexer_kv_dtype fp8 \
--enable-auto-tool-choice --tool-call-parser qwen4 --reasoning-parser qwen4 \
--speculative-config '{{"method":"mtp","num_speculative_tokens":2,"index_share_for_mtp_iteration":true}}' \
--kv-cache-metrics

[Service]
Restart=on-failure
RestartSec=20
TimeoutStartSec=1800

[Install]
WantedBy=multi-user.target
"""
    assert rendered == expected
