"""Exercise the NVIDIA artifact loader against an overridden registry directory."""

import os
from pathlib import Path
import subprocess
import tempfile

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("task_name", ["load-registry", "cache-sync"])
def test_artifact_loader_uses_the_nvidia_registry_directory(tmp_path, task_name):
    registry_dir = tmp_path / "registry"
    registry_dir.mkdir()
    (registry_dir / "fixture-artifacts.yml").write_text(
        yaml.safe_dump({"_llm_model_artifacts": [{"artifact_id": "fixture"}]}),
        encoding="utf-8",
    )

    playbook_dir = tmp_path / "playbook"
    playbook_dir.mkdir()
    (tmp_path / "llm-models.d").mkdir()
    task_file = ROOT / f"roles/nvidia_gpu_guest/tasks/{task_name}.yml"
    loader_task = next(
        task
        for task in yaml.safe_load(task_file.read_text(encoding="utf-8"))
        if task.get("ansible.builtin.include_role", {}).get("tasks_from") == "load-artifacts.yml"
    )
    playbook = playbook_dir / "loader.yml"
    playbook.write_text(
        yaml.safe_dump(
            [
                {
                    "hosts": "localhost",
                    "gather_facts": False,
                    "vars": {"nvidia_gpu_guest_registry_dir": str(registry_dir)},
                    "tasks": [
                        loader_task,
                        {
                            "name": "Verify the selected artifact",
                            "ansible.builtin.assert": {
                                "that": [
                                    "llm_gpu_serving_model_artifacts | map(attribute='artifact_id') | list == ['fixture']"
                                ]
                            },
                        },
                    ],
                }
            ]
        ),
        encoding="utf-8",
    )

    collections_path = tmp_path / "collections"
    collection = collections_path / "ansible_collections/jpe_ansible/llm_serving"
    collection.parent.mkdir(parents=True)
    collection.symlink_to(ROOT, target_is_directory=True)
    env = os.environ | {
        "ANSIBLE_COLLECTIONS_PATH": str(collections_path),
        "ANSIBLE_NOCOLOR": "1",
    }
    env.pop("ANSIBLE_CONFIG", None)
    env.pop("ANSIBLE_INVENTORY", None)

    with tempfile.TemporaryDirectory(prefix="ansible-local-", dir="/tmp") as local_temp:
        env["ANSIBLE_LOCAL_TEMP"] = local_temp
        env["TMPDIR"] = local_temp
        result = subprocess.run(
            ["ansible-playbook", "-i", "localhost,", "-c", "local", str(playbook)],
            cwd=playbook_dir,
            env=env,
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )

    assert result.returncode == 0, result.stdout + result.stderr
