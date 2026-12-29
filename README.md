# ansible-collection-llm-serving

[![CI][ci-badge]][ci-workflow]
[![Release][release-badge]][release-page]
[![License](https://img.shields.io/github/license/jpe-ansible/ansible-collection-llm-serving)](LICENSE)

Ansible collection for GPU and CPU model serving. Galaxy name: `jpe_ansible.llm_serving`.

## Supported systems

| Role | Purpose | Systems |
| --- | --- | --- |
| [llm_gpu_serving](roles/llm_gpu_serving/README.md) | Serves models with several engines in one GPU guest. | not declared |
| [nvidia_gpu_guest](roles/nvidia_gpu_guest/README.md) | Installs the NVIDIA userspace, CUDA, uv and the model cache. | not declared |
| [nvidia_container_toolkit](roles/nvidia_container_toolkit/README.md) | Gives Docker access to an NVIDIA GPU. | not declared |
| [vllm_serving](roles/vllm_serving/README.md) | Serves models with vLLM in its own GPU guest. | not declared |
| [vllm_container_serving](roles/vllm_container_serving/README.md) | Serves a model with the vLLM image as a Podman Quadlet unit. | Debian 12, 13 |
| [sglang_serving](roles/sglang_serving/README.md) | Serves a model with SGLang as a systemd unit. | not declared |
| [strata_serving](roles/strata_serving/README.md) | Serves a GGUF model with Strata. | not declared |
| [llamacpp_serving](roles/llamacpp_serving/README.md) | Serves models with llama.cpp in its own GPU guest. | not declared |
| [llamacpp_release](roles/llamacpp_release/README.md) | Downloads the pinned llama.cpp release for the serving roles. | not declared |
| [llama_cpp](roles/llama_cpp/README.md) | Serves small models with llama.cpp on ROCm, Vulkan or the CPU. | not declared |
| [llm_model_trial](roles/llm_model_trial/README.md) | Serves one candidate model for a trial, then restores the baseline. | not declared |
| [llm_serving_declared_metrics](roles/llm_serving_declared_metrics/README.md) | Publishes the declared capacity as metrics. | not declared |
| [laya_systemone](roles/laya_systemone/README.md) | Runs the Laya English System One classifier on a GPU guest. | Debian 12, 13 |
| [ollama](roles/ollama/README.md) | Serves models with Ollama on an AMD ROCm GPU. | not declared |

Systems are those that the role metadata declares or a Molecule scenario runs.

`nvidia_container_toolkit`, `nvidia_gpu_guest`, `vllm_container_serving` and `ollama` download packages for x86_64.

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

Apache-2.0. See [LICENSE](LICENSE).

[ci-badge]: https://github.com/jpe-ansible/ansible-collection-llm-serving/actions/workflows/ci-gate.yml/badge.svg?branch=main
[ci-workflow]: https://github.com/jpe-ansible/ansible-collection-llm-serving/actions/workflows/ci-gate.yml?query=branch%3Amain
[release-badge]: https://img.shields.io/github/v/release/jpe-ansible/ansible-collection-llm-serving?sort=semver
[release-page]: https://github.com/jpe-ansible/ansible-collection-llm-serving/releases
[collection-guide]: https://docs.ansible.com/ansible/latest/community/collection_contributors/index.html
