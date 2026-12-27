"""Render primary and all-profile unit contracts using the checkout's enabled profiles."""

import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_host_contracts(tmp_path):
    defaults = yaml.safe_load((ROOT / "roles/llm_gpu_serving/defaults/main/10-profiles.yml").read_text())
    profiles = [
        {"profile": name, "artifact_id": "fixture", "client_model_id": name}
        for name, profile in defaults["llm_profiles"].items() if profile.get("enabled", True)
    ]
    (tmp_path / "60-gpu.yml").write_text(yaml.safe_dump({"_llm_registry_gpu": profiles}))
    (tmp_path / "61-gpu-sweeps.yml").write_text("_llm_registry_gpu_sweeps: []\n")
    (tmp_path / "62-gpu-matrix.yml").write_text("_llm_registry_gpu_matrix: []\n")
    fixture = ROOT / "tests/nvidia_gpu_guest/fixtures/fixture-artifacts.yml"
    (tmp_path / fixture.name).symlink_to(fixture)
    result = subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "-c", "local", "-e", "ansible_become=false ansible_pipelining=true",
         "-e", f"llm_gpu_serving_registry_dir={tmp_path}",
         "tests/llm_gpu_legacy/test_render_host_contract.yml", "tests/llm_gpu_legacy/test_render_host_contract_all.yml"],
        cwd=ROOT, capture_output=True, text=True, timeout=120, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
