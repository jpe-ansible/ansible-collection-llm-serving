import runpy
import sys
from pathlib import Path
from unittest.mock import Mock, call

import yaml
from jinja2 import Template

ROOT = Path(__file__).resolve().parents[2]
ROLE = ROOT / "roles/nvidia_gpu_guest"


def _load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_fan_control_is_disabled_by_default():
    defaults = _load(ROLE / "defaults/main/00-core.yml")

    assert defaults["nvidia_gpu_guest_fan_control_enabled"] is False
    assert "renovate: datasource=pypi depName=nvidia-ml-py" in (
        ROLE / "defaults/main/00-core.yml"
    ).read_text(encoding="utf-8")


def test_nvml_control_is_installed_enabled_and_run_during_converge():
    main = _load(ROLE / "tasks/main.yml")
    includes = [task.get("ansible.builtin.include_tasks") for task in main]
    assert includes.index("install-nvidia-userspace.yml") < includes.index(
        "install-fan-control.yml"
    )

    tasks = _load(ROLE / "tasks/install-fan-control.yml")
    install = next(
        task["ansible.builtin.command"]
        for task in tasks
        if task.get("name") == "Install the pinned NVML Python bindings"
    )
    assert install["argv"][-1] == "nvidia-ml-py=={{ nvidia_gpu_guest_nvml_version }}"

    unit = next(
        task["ansible.builtin.systemd_service"]
        for task in tasks
        if task.get("name") == "Enable the GPU fan-control unit for boot"
    )
    assert unit["enabled"] is True
    assert any(
        task.get("name") == "Set every NVIDIA GPU fan to 100 percent now"
        for task in tasks
    )


def test_fan_control_uses_nvml_for_every_fan_and_preserves_firmware_errors(monkeypatch, capsys):
    nvml = Mock(NVMLError=RuntimeError)
    nvml.nvmlDeviceGetCount.return_value = 1
    nvml.nvmlDeviceGetHandleByIndex.return_value = 0
    nvml.nvmlDeviceGetNumFans.return_value = 2
    nvml.nvmlDeviceSetFanSpeed_v2.side_effect = [RuntimeError("firmware refusal"), None]
    monkeypatch.setitem(sys.modules, "pynvml", nvml)
    main = runpy.run_path(str(ROLE / "files/set-fan-speed.py"))["main"]
    assert main() == 1
    assert nvml.nvmlDeviceSetFanSpeed_v2.call_args_list == [call(0, 0, 100), call(0, 1, 100)]
    assert "RuntimeError: firmware refusal" in capsys.readouterr().err
    nvml.nvmlShutdown.assert_called_once()


def test_fan_control_unit_runs_after_dcgm_at_boot():
    unit = (ROLE / "templates/nvidia-gpu-fan-control.service.j2").read_text(
        encoding="utf-8"
    )

    unit = Template(unit).render(nvidia_gpu_guest_nvml_python="/opt/venv/bin/python")
    assert "After=nvidia-dcgm.service" in unit
    assert "Requires=nvidia-dcgm.service" in unit
    assert "ExecStart=/opt/venv/bin/python" in unit
    assert "WantedBy=multi-user.target" in unit
