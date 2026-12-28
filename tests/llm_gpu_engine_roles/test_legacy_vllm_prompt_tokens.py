"""Both legacy vLLM units report cached prompt tokens and bound one answer."""

from os.path import dirname

import jinja2
import pytest
from test_engine_profiles import (
    LEGACY_ROOT,
    REGISTRY_MODEL,
    _comment_filter,
    _exec_start,
    _vllm_profiles,
)
from test_legacy_vllm_sweep_profiles import _render_legacy


@pytest.mark.parametrize("host", [False, True], ids=["guest", "host"])
def test_legacy_vllm_unit_returns_prompt_token_details_and_bounds_one_answer(host):
    name = "qwen36-35b-a3b"
    profile = _vllm_profiles()[name]
    if host:
        env = jinja2.Environment(loader=jinja2.FileSystemLoader(LEGACY_ROOT / "templates"), undefined=jinja2.StrictUndefined, trim_blocks=True)
        env.filters.update(comment=_comment_filter, dirname=dirname)
        unit = env.get_template("llm-gpu-serving-host.service.j2").render(
            ansible_managed="Managed by Ansible",
            llm_gpu_serving_host_profile_name=name,
            llm_gpu_serving_host_profile={**profile, "port": 10434},
            llm_gpu_serving_host_registry_model=REGISTRY_MODEL,
            llm_gpu_serving_host_working_directory="/srv",
            llm_gpu_serving_host_hf_home="/cache",
            llm_gpu_serving_host_vllm_bin="/usr/bin/vllm",
            llm_gpu_serving_host_model_dir="/cache/model",
            llm_gpu_serving_host_bind_host="192.0.2.10",
            llm_gpu_serving_host_tool_call_parser=profile["tool_call_parser"],
            llm_gpu_serving_host_reasoning_parser=profile["reasoning_parser"],
        )
    else:
        unit = _render_legacy(name, profile)
    assert "--enable-prompt-tokens-details" in _exec_start(unit).split()
    assert "--override-generation-config '{\"max_new_tokens\": 32768}'" in _exec_start(unit)
