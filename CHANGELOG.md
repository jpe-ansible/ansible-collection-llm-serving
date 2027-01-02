# Changelog

## [0.9.0](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.8.1...v0.9.0) (2027-01-02)


### Features

* **filter:** return the tokens at which a session is compacted ([#79](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/79)) ([628e481](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/628e481fd7b8292e3b065b93037008e275174fc2))

## [0.8.1](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.8.0...v0.8.1) (2027-01-02)


### Bug Fixes

* **vllm_container_serving:** calculate the width of the Qwen4 profile ([#76](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/76)) ([867c3fd](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/867c3fd1fbbdc7514e46b16afa8a896f1f7edd8d))

## [0.8.0](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.7.6...v0.8.0) (2027-01-01)


### Features

* **vllm_container_serving:** derive the parallel width from the cache capacity ([8bac377](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/8bac37775fb2780f6412d25ff5e79e3a26d224f6))

## [0.7.6](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.7.5...v0.7.6) (2026-12-31)


### Bug Fixes

* **llm-serving:** require declared cache mounts ([#54](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/54)) ([1a1958f](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/1a1958f24e67fec40e0bce61bc58ddf79aeecc7a))

## [0.7.5](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.7.4...v0.7.5) (2026-12-29)


### Bug Fixes

* **ollama:** install one verified release ([#67](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/67)) ([719faf4](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/719faf48f4979c2d189b06243dcd24dca9e6c762))

## [0.7.4](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.7.3...v0.7.4) (2026-12-29)


### Bug Fixes

* **strata_serving:** validate the generated configuration only when the run writes it ([#65](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/65)) ([0a5550e](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/0a5550ea11c15fa8b44a66a6c9de9bcb09347f50))

## [0.7.3](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.7.2...v0.7.3) (2026-12-29)


### Bug Fixes

* **galaxy:** ship only the files of the collection ([#62](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/62)) ([b9beac7](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/b9beac73ee74340fac1ad98546a43fe9ea677d29))

## [0.7.2](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.7.1...v0.7.2) (2026-12-28)


### Bug Fixes

* **vllm_container_serving:** serve 20 requests at once with the Qwen4 profile ([#59](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/59)) ([647189e](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/647189ec51beef6ab24c6f0470af2b694b3d8893))

## [0.7.1](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.7.0...v0.7.1) (2026-12-28)


### Bug Fixes

* **vllm_container_serving:** take the container toolkit from the CUDA source ([#57](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/57)) ([cbeace0](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/cbeace0b9715e51b6bdc58ca84b986f6833dd300))

## [0.7.0](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.6.2...v0.7.0) (2026-12-28)


### Features

* bound one answer at every vLLM server ([#55](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/55)) ([20033b6](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/20033b68198a03a865934c451acb864f22daab8c))

## [0.6.2](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.6.1...v0.6.2) (2026-12-27)


### Bug Fixes

* **renovate:** track every version pin ([#51](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/51)) ([6c34dda](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/6c34dda136ca023e8ac5050958aa242c412ebb2c))

## [0.6.1](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.6.0...v0.6.1) (2026-12-27)


### Bug Fixes

* **nvidia_gpu_guest:** load artifacts from the caller's registry directory ([#48](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/48)) ([13875d5](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/13875d5f135c3f6349ac64805d559b282fd9c919))

## [0.6.0](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.5.1...v0.6.0) (2026-12-25)


### Features

* meet the Ansible collection requirements ([#44](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/44)) ([84d5517](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/84d551726e49ba1886c5bea622a1a5cb34d9241d))

## [0.5.1](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.5.0...v0.5.1) (2026-12-25)


### Bug Fixes

* **nvidia-gpu-guest:** install the exporter version that fits the core package ([#40](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/40)) ([858efcc](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/858efcca028bffddee23dd25b4b1083d300f6496))

## [0.5.0](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.4.0...v0.5.0) (2026-12-25)


### Features

* describe the arguments of the remaining serving roles ([#38](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/38)) ([e527262](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/e527262ac284fe57806cabed40209cd4b4b3a549))

## [0.4.0](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.3.0...v0.4.0) (2026-12-24)


### Features

* describe the arguments of ollama and vllm_serving and sglang_serving and llm_serving_declared_metrics ([#33](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/33)) ([b46acb1](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/b46acb1c9c1c0215caf484965910f862a69df9fa))

## [0.3.0](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.2.2...v0.3.0) (2026-12-24)


### Features

* describe the arguments of llamacpp_serving and nvidia_container_toolkit ([#31](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/31)) ([d2af79e](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/d2af79eb8dd07e91332f5b6e50403c7a3c528ed2))

## [0.2.2](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.2.1...v0.2.2) (2026-12-24)


### Bug Fixes

* **llm_gpu_serving:** start the model store check with Python ([#29](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/29)) ([1b4378f](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/1b4378f5e7fb5f7beeb088e5a23cbc899d44d653))

## [0.2.1](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.2.0...v0.2.1) (2026-12-23)


### Bug Fixes

* **llm_gpu_serving:** read the model registry beside the playbooks ([#25](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/25)) ([7f5018d](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/7f5018d60bc0346bd5ecff4393a6f93facc105cc))

## [0.2.0](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.1.5...v0.2.0) (2026-12-23)


### Features

* **vllm_container_serving:** add the container serving role ([#23](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/23)) ([b966ef1](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/b966ef1de7a61b3d5aaba8c14432754338f80c37))

## [0.1.5](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.1.4...v0.1.5) (2026-12-23)


### Bug Fixes

* **roles:** level the serving roles with their source ([#21](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/21)) ([a8363d9](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/a8363d9067a1d4cf9eca7ead04b8dacda9763bc5))

## [0.1.4](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.1.3...v0.1.4) (2026-12-21)


### Bug Fixes

* **roles:** sync shared roles with the source ([#18](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/18)) ([6a39cb9](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/6a39cb9c49380f95caca6a3788f4adef92712c52))
* **roles:** sync shared roles with the source ([#19](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/19)) ([6a39cb9](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/6a39cb9c49380f95caca6a3788f4adef92712c52))

## [0.1.3](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.1.2...v0.1.3) (2026-12-19)


### Bug Fixes

* **jinja:** write the baseline profile backreference with one backslash ([#16](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/16)) ([d6c2042](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/d6c204215d1647086c4b2b84115e2893fcc77ef1))

## [0.1.2](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.1.1...v0.1.2) (2026-12-12)


### Bug Fixes

* **ci:** run the merge gate even when the run is cancelled ([#11](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/11)) ([235bde2](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/235bde2c4671e4a3473935146fb221941179f2f9))

## [0.1.1](https://github.com/jpe-ansible/ansible-collection-llm-serving/compare/v0.1.0...v0.1.1) (2026-12-12)


### Bug Fixes

* **ci:** fail the merge gate when any CI job fails ([#5](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/5)) ([87659d8](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/87659d844dcf61f02b5d90e597f626b28a421164))
* **release:** publish releases instead of leaving them as drafts ([#7](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/7)) ([9d1b0c2](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/9d1b0c26fcca0b505b976c006cbd5924762ac585))

## 0.1.0 (2026-12-07)


### Features

* import the llm-serving roles ([#1](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/1)) ([cc9b696](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/cc9b6965570f06907da17ca1da6a4e399390e828))


### Bug Fixes

* start releases at 0.1.0 ([#3](https://github.com/jpe-ansible/ansible-collection-llm-serving/issues/3)) ([973e84a](https://github.com/jpe-ansible/ansible-collection-llm-serving/commit/973e84ac011f7297b6a819a469f0617acda39064))

## Changelog
