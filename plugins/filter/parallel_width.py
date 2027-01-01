from __future__ import annotations

from typing import Any

from jinja2 import pass_context

DOCUMENTATION = r"""
name: llm_parallel_width
author: jpe-ansible
version_added: "0.8.0"
short_description: Return a serving profile's parallel width
description:
  - A profile without C(kv_cache_tokens) returns its C(max_num_seqs).
  - A profile with C(kv_cache_tokens) returns the number of sessions the cache holds, and never
    more than the ceiling. A C(max_num_seqs) it also writes is returned when it is not above that
    number, and fails otherwise.
  - A session is compacted at C(llm_session_compaction_fraction) of its context (default 0.5), so on
    average it holds no more than that share.
  - C(llm_parallel_width_ceiling) (default 20) is the ceiling. Both variables are read from the play.
options:
  _input:
    description: Serving profile with C(max_num_seqs), or with C(kv_cache_tokens) and C(max_model_len).
    type: dict
    required: true
"""

EXAMPLES = r"""
- name: Read a profile's parallel width
  ansible.builtin.set_fact:
    parallel_width: "{{ profile | jpe_ansible.llm_serving.llm_parallel_width }}"
"""

RETURN = r"""
_value:
  description: Parallel width.
  type: int
"""


@pass_context
def parallel_width(context: Any, profile: dict[str, Any]) -> int:
    if "kv_cache_tokens" not in profile:
        return int(profile["max_num_seqs"])
    written = profile.get("max_num_seqs")
    fraction = float(context.get("llm_session_compaction_fraction", 0.5))
    ceiling = int(context.get("llm_parallel_width_ceiling", 20))
    width = min(ceiling, int(int(profile["kv_cache_tokens"]) // (int(profile["max_model_len"]) * fraction)))
    if written is None:
        return width
    if int(written) > width:
        raise ValueError(f"max_num_seqs {written} is above the width {width} that the cache and the ceiling allow")
    return int(written)


class FilterModule:
    def filters(self) -> dict[str, Any]:
        return {"llm_parallel_width": parallel_width}
