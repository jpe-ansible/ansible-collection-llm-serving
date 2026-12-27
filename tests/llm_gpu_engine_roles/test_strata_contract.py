"""Contract for the pinned Strata GPU serving role."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
ROLE_ROOT = REPO_ROOT / "roles/strata_serving"


def _load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_role_pins_the_trusted_artifact_and_supported_batch_sizes():
    defaults = _load(ROLE_ROOT / "defaults/main/00-engine.yml")

    assert re.fullmatch(r"[0-9a-f]{40}", defaults["strata_serving_version"])
    assert defaults["strata_serving_artifact_id"] == "flash-next-iq3-s"
    assert defaults["strata_serving_trusted_repo"] == (
        "{{ nvidia_gpu_guest_artifacts_by_id[strata_serving_artifact_id].hf_repo }}"
    )
    assert defaults["strata_serving_context_tokens"] == 65536
    assert defaults["strata_serving_parallel"] in [1, 4, 8]
    assert defaults["strata_serving_request_lines"] == 1


def test_role_uses_official_setup_and_requires_the_generated_mtp_config():
    tasks = _load(ROLE_ROOT / "tasks/main.yml")
    serialized = yaml.safe_dump(tasks)

    assert "./setup.sh" in serialized
    assert "--setup" in serialized
    assert "--gguf-dir" in serialized
    assert "--parallel" in serialized
    assert "--no-start" in serialized
    assert "strata_serving_config_final.parallel" in serialized
    assert "--mtp" in serialized
    assert "strata_serving_config_final.args" in serialized
    assert "STRATA_REQUEST_LINES" in serialized
    assert "/metrics?format=prometheus" in serialized
    assert "api_key" not in serialized.lower()


def test_systemd_serves_the_generated_openai_compatible_runner_without_secrets():
    unit = (ROLE_ROOT / "templates/strata-serving.service.j2").read_text(encoding="utf-8")

    assert "ExecStart={{ strata_serving_run_script }}" in unit
    assert "Environment=STRATA_REQUEST_LINES={{ strata_serving_request_lines }}" in unit
    assert "EnvironmentFile" not in unit
    assert "api_key" not in unit.lower()


def _walk(tasks):
    for task in tasks:
        yield task
        for child_key in ("block", "rescue", "always"):
            yield from _walk(task.get(child_key, []))
