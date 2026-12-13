"""Hub file-tree metadata selection filter."""

from __future__ import annotations

from typing import Any

from ansible_collections.jpe_ansible.llm_serving.plugins.module_utils.model_trial import (
    metadata_paths,
    sized_files,
)

DOCUMENTATION = r"""
name: llm_model_trial_metadata_paths
author: jpe-ansible
version_added: "0.1.0"
short_description: Return sorted metadata paths from a Hub file tree
description:
  - C(llm_model_trial_metadata_paths) returns sorted metadata paths from a Hub file tree.
options:
  _input:
    description: For C(llm_model_trial_metadata_paths), the Hub file tree.
    type: raw
    required: true
"""

EXAMPLES = r"""
- name: Get model metadata files from a Hub tree
  ansible.builtin.set_fact:
    llm_model_trial_metadata: "{{ hub_file_tree | llm_model_trial_metadata_paths }}"
"""

RETURN = r"""
_value:
  description:
    - For C(llm_model_trial_metadata_paths), the sorted metadata file paths.
  type: raw
"""


def select_metadata_paths(tree: list[dict[str, Any]]) -> list[str]:
    return metadata_paths(sized_files(tree))


class FilterModule:
    def filters(self) -> dict[str, Any]:
        return {"llm_model_trial_metadata_paths": select_metadata_paths}
