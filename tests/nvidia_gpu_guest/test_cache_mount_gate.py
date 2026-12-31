"""The writable model cache mount is checked before any task changes a path under it."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
NVIDIA_TASKS = REPO_ROOT / "roles/nvidia_gpu_guest" / "tasks"
GATE = NVIDIA_TASKS / "assert-cache-mount.yml"
ENGINE_ROLES = ("llamacpp_serving", "vllm_serving")
CHANGE_TASK = "TASK [Change a path under the mount]"
PROBE = {"name": "Change a path under the mount", "ansible.builtin.debug": {"msg": "reached"}}


def _tasks(path: Path) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("entry", [NVIDIA_TASKS / "main.yml", NVIDIA_TASKS / "cache-sync.yml"])
def test_gate_is_the_first_task_of_each_entry_point(entry: Path) -> None:
    assert _tasks(entry)[0]["ansible.builtin.include_tasks"] == "assert-cache-mount.yml"


@pytest.mark.parametrize("role", ENGINE_ROLES)
def test_engine_roles_run_the_shared_gate_before_their_own_checks(role: str) -> None:
    main = _tasks(REPO_ROOT / f"roles/{role}/tasks/main.yml")
    assert main[0]["ansible.builtin.include_role"]["name"] == "jpe_ansible.llm_serving.nvidia_gpu_guest"
    validation = _tasks(REPO_ROOT / f"roles/{role}/tasks/validate-profiles.yml")
    assert all("ansible.builtin.stat" not in task for task in validation)


def _run_gate(tmp_path: Path, mount: str, *, mounted: bool = False) -> subprocess.CompletedProcess:
    playbook = tmp_path / "gate.yml"
    playbook.write_text(
        yaml.safe_dump(
            [
                {
                    "name": "Run the model-cache mount gate",
                    "hosts": "localhost",
                    "gather_facts": False,
                    "tasks": [{"ansible.builtin.include_tasks": str(GATE)}, PROBE],
                }
            ],
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    # An extra variable outranks the registered result, so it stands in for the filesystem of root.
    root_dev = -1 if mounted or not Path(mount).exists() else Path(mount).stat().st_dev
    return subprocess.run(
        [
            "ansible-playbook",
            "-i",
            "localhost,",
            "-c",
            "local",
            "-e",
            json.dumps(
                {
                    "nvidia_gpu_guest_model_cache_mount_path": mount,
                    "nvidia_gpu_guest_root_stat": {"stat": {"dev": root_dev}},
                }
            ),
            str(playbook),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("path, message", [
    ("", "writable local cache mount path must be declared"),
    ("not-mounted", "must already exist as a directory"),
])
def test_invalid_mount_fails_before_any_change(tmp_path: Path, path, message) -> None:
    result = _run_gate(tmp_path, str(tmp_path / path) if path else "")
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert message in output, output
    assert CHANGE_TASK not in output, output
    assert not (tmp_path / "not-mounted").exists()


def test_existing_mount_directory_passes_and_reaches_the_change(tmp_path: Path) -> None:
    cache = tmp_path / "cache"
    cache.mkdir()
    result = _run_gate(tmp_path, str(cache), mounted=True)
    output = result.stdout + result.stderr

    assert result.returncode == 0, output
    assert CHANGE_TASK in output, output


@pytest.mark.skipif(os.geteuid() == 0, reason="root can write a 0555 directory; CI runs as a normal user")
def test_read_only_mount_fails_before_any_change(tmp_path: Path) -> None:
    cache = tmp_path / "read-only-cache"
    cache.mkdir()
    cache.chmod(0o555)
    try:
        result = _run_gate(tmp_path, str(cache), mounted=True)
    finally:
        cache.chmod(0o755)
    output = result.stdout + result.stderr

    assert result.returncode != 0, output
    assert "this converge can write" in output, output
    assert CHANGE_TASK not in output, output


def test_declared_path_on_root_filesystem_fails_before_any_change(tmp_path: Path) -> None:
    cache = tmp_path / "cache"
    cache.mkdir()
    result = _run_gate(tmp_path, str(cache))
    output = result.stdout + result.stderr

    assert result.returncode != 0, output
    assert "A path on the root filesystem" in output, output
    assert CHANGE_TASK not in output, output
