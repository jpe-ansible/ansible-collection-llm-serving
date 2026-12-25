from pathlib import Path

import yaml

DEFAULTS = Path(__file__).resolve().parents[1] / "roles/nvidia_gpu_guest/defaults/main/20-dcgm-exporter.yml"


def test_exporter_file_and_core_fit_the_exporter_version():
    pins = yaml.safe_load(DEFAULTS.read_text(encoding="utf-8"))
    exporter = pins["nvidia_gpu_guest_dcgm_exporter_version"]
    assert pins["nvidia_gpu_guest_dcgm_exporter_deb12_filename"].split("_")[1].startswith(f"{exporter}.")
    # The package of exporter 4.10 depends on core >= 4.8.0 and << 4.9.
    core = pins["nvidia_gpu_guest_dcgm_version"]
    assert (exporter.rsplit(".", 1)[0], core.rsplit(".", 1)[0]) == ("4.10", "4.8")
