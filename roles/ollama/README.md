# ollama

Deploys **Ollama** as a local LLM inference server with an AMD **ROCm** GPU in
an LXC. The role does not provision models.

## Installation

Apply the role after the LXC exists and its GPU device nodes are available. The
role expects `/dev/kfd` and `/dev/dri` to be passed through by the host setup.

## What it does

- Installs `curl`, `ca-certificates`, `zstd` (a minimal LXC template lacks them;
  the installer and the ROCm archive need them).
- Installs one version of Ollama with the script of that release (creates the `ollama`
  user + systemd unit). An installed Ollama keeps its version.
- Verifies the script and the ROCm archive against the checksum list of the release.
- Overlays the **ROCm runtime** tarball (the installer ships CPU/NVIDIA libs only).
- Adds `ollama` to whatever groups own the passed-in GPU device nodes (resolved at
  runtime via `stat`), so the service can open `/dev/kfd` + `/dev/dri` regardless of
  how the host GIDs map to container group names.
- Writes a systemd environment drop-in with the Ollama bind address, model
  directory, AMD GPU architecture override, flash-attention, and keep-alive settings.
- Restart-on-failure is applied by the shared systemd restart policy.
- Does not stage or register a model. Model provisioning and request routing are
  supplied by the caller.

## Key variables

| Var | Default | Purpose |
| --- | --- | --- |
| `ollama_version` | pinned release | Version of a first install |
| `ollama_api_port` | `tofu_data.constants.service_ports.ollama_api` | API port (no hardcode) |
| `ollama_models_dir` | `/var/lib/ollama` | Model store directory |
| `ollama_hsa_override_gfx_version` | `10.3.0` | AMD GPU architecture override |

## Usage

Select the target through the caller's inventory and apply the role after GPU
device passthrough is ready.

## Verify

Confirm that ROCm can see the GPU from inside the LXC, then query Ollama's
OpenAI-compatible `/v1/models` endpoint. The response is empty until a model is
provisioned and routed to Ollama.
