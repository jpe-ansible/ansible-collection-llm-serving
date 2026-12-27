"""Check the shared model-cache CLI version and update policy."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
HF_VERSION = "2.8.0"


def test_shared_role_environment_prevents_the_pinned_cli_update_request():
    for role in ("nvidia_gpu_guest", "llm_gpu_serving"):
        core = yaml.safe_load((ROOT / f"roles/{role}/defaults/main/00-core.yml").read_text())
        version = core[f"{role}_huggingface_hub_version"]
        assert version == HF_VERSION
    defaults = yaml.safe_load(
        (ROOT / "roles/llamacpp_release" / "defaults/main/00-release.yml").read_text()
    )
    value = defaults["llamacpp_release_proxy_environment"]["HF_HUB_DISABLE_UPDATE_CHECK"]
    assert value == "1"
