# ansible-collection-llm-serving

[![CI][ci-badge]][ci-workflow]
[![Release][release-badge]][release-page]
[![License](https://img.shields.io/github/license/jpe-ansible/ansible-collection-llm-serving)](LICENSE)

Ansible collection for GPU and CPU model serving. Galaxy name: `jpe_ansible.llm_serving`.

## Supported systems

| Role | Purpose | Systems |
| --- | --- | --- |
| [llm_gpu_serving](roles/llm_gpu_serving/README.md) | llm gpu serving | not declared |
| [nvidia_gpu_guest](roles/nvidia_gpu_guest/README.md) | nvidia gpu guest | not declared |
| [nvidia_container_toolkit](roles/nvidia_container_toolkit/README.md) | nvidia container toolkit | not declared |
| [vllm_serving](roles/vllm_serving/README.md) | vllm serving | not declared |
| [vllm_container_serving](roles/vllm_container_serving/README.md) | Serve vLLM in a Podman Quadlet unit | Debian bookworm, Debian trixie |
| [sglang_serving](roles/sglang_serving/README.md) | sglang serving | not declared |
| [strata_serving](roles/strata_serving/README.md) | strata serving | not declared |
| [llamacpp_serving](roles/llamacpp_serving/README.md) | llamacpp serving | not declared |
| [llamacpp_release](roles/llamacpp_release/README.md) | llamacpp release | not declared |
| [llama_cpp](roles/llama_cpp/README.md) | llama cpp | not declared |
| [llm_model_trial](roles/llm_model_trial/README.md) | llm model trial | not declared |
| [llm_serving_declared_metrics](roles/llm_serving_declared_metrics/README.md) | llm serving declared metrics | not declared |
| [laya_systemone](roles/laya_systemone/README.md) | Run the Laya English System One classifier on a GPU guest | Debian bookworm, Debian trixie |
| [ollama](roles/ollama/README.md) | ollama | not declared |

Systems are those that the role metadata declares or a Molecule scenario runs.

The `nvidia_container_toolkit`, `nvidia_gpu_guest`, and `vllm_container_serving` roles use x86_64 package repositories; `ollama` downloads an amd64 ROCm runtime.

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

## License

Apache-2.0 license. See [LICENSE](LICENSE).

[ci-badge]: https://github.com/jpe-ansible/ansible-collection-llm-serving/actions/workflows/ci-gate.yml/badge.svg?branch=main
[ci-workflow]: https://github.com/jpe-ansible/ansible-collection-llm-serving/actions/workflows/ci-gate.yml?query=branch%3Amain
[release-badge]: https://img.shields.io/github/v/release/jpe-ansible/ansible-collection-llm-serving?sort=semver
[release-page]: https://github.com/jpe-ansible/ansible-collection-llm-serving/releases
[collection-guide]: https://docs.ansible.com/ansible/latest/community/collection_contributors/index.html
