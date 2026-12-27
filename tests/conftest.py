"""Load the checkout by collection name in both Python and local Ansible plays."""

import tempfile
from pathlib import Path

import pytest


def pytest_configure(config):
    directory = tempfile.TemporaryDirectory()
    config.add_cleanup(directory.cleanup)
    collection = Path(directory.name) / "ansible_collections/jpe_ansible/llm_serving"
    collection.parent.mkdir(parents=True)
    collection.symlink_to(Path(__file__).resolve().parents[1], target_is_directory=True)
    patch = pytest.MonkeyPatch()
    config.add_cleanup(patch.undo)
    patch.syspath_prepend(directory.name)
    patch.setenv("ANSIBLE_COLLECTIONS_PATH", directory.name)
