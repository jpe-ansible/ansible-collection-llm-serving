"""Replay local model-store checksums and sanitized target-file provenance."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest
import yaml
from test_model_store import LOCAL_VERIFIER

ROOT = Path(__file__).resolve().parents[2]

_VERIFIER_SPEC = importlib.util.spec_from_file_location("verify_local_model_store", LOCAL_VERIFIER)
assert _VERIFIER_SPEC is not None and _VERIFIER_SPEC.loader is not None
_VERIFIER = importlib.util.module_from_spec(_VERIFIER_SPEC)
_VERIFIER_SPEC.loader.exec_module(_VERIFIER)


def test_cache_sync_roles_call_the_shared_read_only_sidecar_verifier():
    role_tasks = (
        ROOT / "roles/nvidia_gpu_guest" / "tasks/cache-sync.yml",
        ROOT / "roles/llm_gpu_serving" / "tasks/cache-sync.yml",
    )
    for path in role_tasks:
        tasks = yaml.safe_load(path.read_text(encoding="utf-8"))
        verifier_task = next(
            task
            for task in tasks
            if task.get("name") == "Verify local files against pinned download sidecars"
        )
        command = verifier_task["ansible.builtin.script"]["cmd"]
        assert "verify-local-model-store.py" in command
        assert "hf cache verify" not in command
        assert "--mode" not in command
        assert verifier_task["changed_when"] is False
        download = next(task for task in tasks if task.get("name", "").startswith("Download only the registered"))
        assert tasks.index(download) < tasks.index(verifier_task)


def test_sidecar_verifier_checks_hf_lfs_sha256_metadata(tmp_path, capsys):
    root = tmp_path / "model-store" / "example/model"
    relative_path = "weights/model-00001-of-00001.safetensors"
    file_path = root / relative_path
    file_path.parent.mkdir(parents=True)
    payload = b"captured model shard checksum probe"
    file_path.write_bytes(payload)
    revision = "1234567890abcdef1234567890abcdef12345678"
    etag = hashlib.sha256(payload).hexdigest()
    metadata_path = root / ".cache/huggingface/download" / f"{relative_path}.metadata"
    metadata_path.parent.mkdir(parents=True)
    metadata_path.write_text(f"{revision}\n{etag}\n0\n", encoding="utf-8")
    arguments = [
        "--root",
        str(root),
        "--revision",
        revision,
        "--include-globs",
        json.dumps([relative_path]),
    ]

    assert _VERIFIER.main(arguments) == 0
    assert "Verified 1 pinned local model-store file(s)" in capsys.readouterr().out
    assert not (root / ".cache/huggingface/model-store-manifest.json").exists()


@pytest.mark.parametrize("second_metadata", ["missing", "old-revision", "current"])
def test_every_selected_shard_requires_current_sidecar(tmp_path, capsys, second_metadata):
    root = tmp_path / "model-store"
    revision = "1" * 40
    payloads = {
        "model-00001-of-00003.safetensors": b"first shard",
        "model-00002-of-00003.safetensors": b"second shard",
        "model-00003-of-00003.safetensors": b"third shard",
    }
    metadata_root = root / ".cache/huggingface/download"
    metadata_root.mkdir(parents=True)
    for index, (name, payload) in enumerate(payloads.items()):
        (root / name).write_bytes(payload)
        if index == 1 and second_metadata == "missing":
            continue
        sidecar_revision = "2" * 40 if index == 1 and second_metadata == "old-revision" else revision
        etag = hashlib.sha256(payload).hexdigest()
        (metadata_root / f"{name}.metadata").write_text(f"{sidecar_revision}\n{etag}\n0\n")
    arguments = ["--root", str(root), "--revision", revision,
                 "--include-globs", json.dumps(["model-*.safetensors"])]
    if second_metadata == "current":
        assert _VERIFIER.main(arguments) == 0
        assert "Verified 3 pinned local model-store file(s)" in capsys.readouterr().out
        (root / "model-00003-of-00003.safetensors").write_bytes(b"corrupted shard")
        assert _VERIFIER.main(arguments) == 1
        assert "checksum differs" in capsys.readouterr().err
    else:
        assert _VERIFIER.main(arguments) == 1
        expected = "metadata is missing" if second_metadata == "missing" else "metadata revision differs"
        assert expected in capsys.readouterr().err
