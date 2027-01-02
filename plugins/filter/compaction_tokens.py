from __future__ import annotations

from typing import Any

from jinja2 import pass_context

DOCUMENTATION = r"""
name: llm_compaction_tokens
author: jpe-ansible
version_added: "0.9.0"
short_description: Return the tokens at which a session is compacted
description:
  - Returns the share C(llm_session_compaction_fraction) (default 0.5) of a context window. The variable is
    read from the play.
options:
  _input:
    description: Context window in tokens.
    type: float
    required: true
"""

EXAMPLES = r"""
- name: Read the tokens at which a session is compacted
  ansible.builtin.set_fact:
    compaction_tokens: "{{ 524288 | jpe_ansible.llm_serving.llm_compaction_tokens }}"
"""

RETURN = r"""
_value:
  description: Tokens at which a session is compacted.
  type: int
"""


@pass_context
def compaction_tokens(context: Any, window: float) -> int:
    return int(window * float(context.get("llm_session_compaction_fraction", 0.5)))


class FilterModule:
    def filters(self) -> dict[str, Any]:
        return {"llm_compaction_tokens": compaction_tokens}
