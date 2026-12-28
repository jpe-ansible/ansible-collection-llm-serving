"""Verify the router mode, port and capacity in the rendered systemd command."""

from __future__ import annotations

import re
from ipaddress import IPv4Address
from pathlib import Path
from socket import INADDR_ANY

import jinja2
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_PATH = REPO_ROOT / "roles/llama_cpp" / "templates/llama-server.service.j2"

DEFAULT_CONTEXT = {
    "ansible_managed": "Managed by Ansible",
    "llama_cpp_gpu_backend": "vulkan",
    "llama_cpp_user": "llama-cpp",
    "llama_cpp_group": "llama-cpp",
    "llama_cpp_data_dir": "/mnt/model-cache/llama-cpp",
    "llama_cpp_install_dir": "/opt/llama-cpp",
    "llama_cpp_hsa_override_gfx_version": "10.3.0",
    "llama_cpp_server_bin": "/opt/llama-cpp/llama-server",
    "llama_cpp_api_port": 10434,
    "llama_cpp_config_file": "/etc/llama-cpp/models.ini",
    "llama_cpp_models_max": 1,
    "llama_cpp_parallel": 1,
    "llama_cpp_ngl": 99,
}


def _comment_filter(text: str) -> str:
    return "\n".join(f"# {line}" if line else "#" for line in str(text).splitlines())


def render(**overrides) -> str:
    context = {**DEFAULT_CONTEXT, **overrides}
    env = jinja2.Environment(trim_blocks=True, lstrip_blocks=False)
    env.filters["comment"] = _comment_filter
    env.filters["mandatory"] = lambda v, msg="": v
    env.filters["bool"] = bool
    return env.from_string(TEMPLATE_PATH.read_text(encoding="utf-8")).render(**context)


def _exec_start(rendered: str) -> str:
    """ExecStart may continue across lines with a trailing backslash — join
    them into one string before token-matching, the way systemd itself does."""
    match = re.search(r"^ExecStart=(.*?)(?=^\[Install\])", rendered, re.MULTILINE | re.DOTALL)
    assert match, f"no ExecStart found in rendered unit:\n{rendered}"
    return match.group(1).replace("\\\n", " ")


def test_exec_start_carries_router_mode_and_the_mandatory_slot_count():
    assert TEMPLATE_PATH.is_file(), TEMPLATE_PATH
    exec_start = _exec_start(
        render(llama_cpp_config_file="/mnt/x/models.ini", llama_cpp_models_max=1, llama_cpp_parallel=3)
    )
    assert "/opt/llama-cpp/llama-server" in exec_start
    assert "--models-preset /mnt/x/models.ini" in exec_start
    assert "--models-max 1" in exec_start
    assert "--parallel 3" in exec_start
    assert "--metrics" in exec_start
    assert exec_start.split().count("--log-jsonl") == 1


def test_exec_start_listens_on_the_configured_port():
    exec_start = _exec_start(render(llama_cpp_api_port=10434))
    assert f"--host {IPv4Address(INADDR_ANY)} --port 10434" in exec_start


def test_rendering_with_llama_cpp_parallel_unset_fails():
    """Mandatory means mandatory here too — see the identical contract in the
    (now-deleted) llama-swap render test's history: a group that leaves this
    unset must not silently get a working unit."""
    context = {k: v for k, v in DEFAULT_CONTEXT.items() if k != "llama_cpp_parallel"}
    env = jinja2.Environment(trim_blocks=True, lstrip_blocks=False, undefined=jinja2.StrictUndefined)
    env.filters["comment"] = _comment_filter
    env.filters["mandatory"] = lambda v, msg="": v
    env.filters["bool"] = bool
    with pytest.raises(jinja2.exceptions.UndefinedError):
        env.from_string(TEMPLATE_PATH.read_text(encoding="utf-8")).render(**context)
