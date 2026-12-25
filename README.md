# ansible-collection-llm-serving

[![CI][ci-badge]][ci-workflow]
[![Release][release-badge]][release-page]
[![License](https://img.shields.io/github/license/jpe-ansible/ansible-collection-llm-serving)](LICENSE)

Ansible collection for GPU and CPU model serving. Galaxy name: `jpe_ansible.llm_serving`.

## Roles

| Role | Purpose |
| --- | --- |
| `jpe_ansible.llm_serving.llm_gpu_serving` | llm gpu serving |
| `jpe_ansible.llm_serving.nvidia_gpu_guest` | nvidia gpu guest |
| `jpe_ansible.llm_serving.nvidia_container_toolkit` | nvidia container toolkit |
| `jpe_ansible.llm_serving.vllm_serving` | vllm serving |
| `jpe_ansible.llm_serving.vllm_container_serving` | Serve a model with the upstream vLLM container image as a Podman Quadlet unit |
| `jpe_ansible.llm_serving.sglang_serving` | sglang serving |
| `jpe_ansible.llm_serving.strata_serving` | strata serving |
| `jpe_ansible.llm_serving.llamacpp_serving` | llamacpp serving |
| `jpe_ansible.llm_serving.llamacpp_release` | llamacpp release |
| `jpe_ansible.llm_serving.llama_cpp` | llama cpp |
| `jpe_ansible.llm_serving.llm_model_trial` | llm model trial |
| `jpe_ansible.llm_serving.llm_serving_declared_metrics` | llm serving declared metrics |
| `jpe_ansible.llm_serving.laya_systemone` | Run the Laya English System One classifier on a GPU guest |
| `jpe_ansible.llm_serving.ollama` | ollama |

## Tested with

- ansible-core 2.21
- ansible-core 2.22

## Install

```yaml
collections:
  - name: https://github.com/jpe-ansible/ansible-collection-llm-serving.git
    type: git
    version: v0
```

Build and install from a local checkout:

```bash
ansible-galaxy collection build
ansible-galaxy collection install ./jpe_ansible-llm_serving-*.tar.gz
```

## Usage

```yaml
- hosts: all
  roles:
    - role: jpe_ansible.llm_serving.llm_gpu_serving
```

## Support and contributing

- Report issues on [GitHub Issues](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues).
- This collection follows the [Ansible Code of Conduct](https://docs.ansible.com/ansible/latest/community/code_of_conduct.html).
- Releases follow semantic versioning; see [CHANGELOG.md](CHANGELOG.md).
- Contribution rules follow the [Ansible collection contributor guide][collection-guide].

## Licence

Apache-2.0. See [LICENSE](LICENSE).

[ci-badge]: https://github.com/jpe-ansible/ansible-collection-llm-serving/actions/workflows/ci-gate.yml/badge.svg?branch=main
[ci-workflow]: https://github.com/jpe-ansible/ansible-collection-llm-serving/actions/workflows/ci-gate.yml?query=branch%3Amain
[release-badge]: https://img.shields.io/github/v/release/jpe-ansible/ansible-collection-llm-serving?sort=semver
[release-page]: https://github.com/jpe-ansible/ansible-collection-llm-serving/releases
[collection-guide]: https://docs.ansible.com/ansible/latest/community/collection_contributors/index.html
