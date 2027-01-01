from __future__ import annotations

from typing import Any

from jinja2 import pass_context

DOCUMENTATION = r"""
name: llm_parallel_width
author: jpe-ansible
version_added: "0.8.0"
short_description: Calculate a serving profile's parallel width from its cache capacity
description:
  - Returns the number of sessions the cache holds, and never more than the ceiling.
  - A session is compacted at C(llm_session_compaction_fraction) of its context (default 0.5), so on
    average it holds no more than that share.
  - C(llm_parallel_width_ceiling) (default 20) is the ceiling. Both variables are read from the play.
options:
  _input:
    description: Cache capacity of the server in tokens.
    type: int
    required: true
  served_context:
    description: Served context of the profile in tokens.
    type: int
    required: true
"""

EXAMPLES = r"""
- name: Calculate a profile's parallel width
  ansible.builtin.set_fact:
    max_num_seqs: "{{ profile.kv_cache_tokens | jpe_ansible.llm_serving.llm_parallel_width(profile.max_model_len) }}"
"""

RETURN = r"""
_value:
  description: Parallel width.
  type: int
"""


@pass_context
def parallel_width(context: Any, cache_tokens: int, served_context: int) -> int:
    fraction = float(context.get("llm_session_compaction_fraction", 0.5))
    ceiling = int(context.get("llm_parallel_width_ceiling", 20))
    return min(ceiling, int(int(cache_tokens) // (int(served_context) * fraction)))


class FilterModule:
    def filters(self) -> dict[str, Any]:
        return {"llm_parallel_width": parallel_width}
