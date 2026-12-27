from test_engine_profiles import _exec_start, _vllm_profiles
from test_legacy_vllm_sweep_profiles import _render_legacy


def test_legacy_vllm_unit_requests_priority_scheduling():
    name = "qwen36-35b-a3b"
    assert "--scheduling-policy priority" in _exec_start(_render_legacy(name, _vllm_profiles()[name]))
