"""Run the installer download of the ollama role against a local release folder."""

import hashlib
import sys
import subprocess
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import yaml

TASKS = Path(__file__).resolve().parents[1] / "roles/ollama/tasks/main.yml"


@pytest.mark.parametrize("listed, accepted", [(b"installer", True), (b"another file", False)])
def test_the_installer_is_verified_by_the_list_of_its_release(tmp_path, listed, accepted):
    (tmp_path / "install.sh").write_bytes(b"installer")
    (tmp_path / "sha256sum.txt").write_text(f"{hashlib.sha256(listed).hexdigest()}  ./install.sh\n")
    task = next(task for task in yaml.safe_load(TASKS.read_text()) if "install.sh" in str(task.get("ansible.builtin.get_url")))
    target = tmp_path / "downloaded.sh"
    task["ansible.builtin.get_url"]["dest"] = str(target)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(tmp_path)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    play = tmp_path / "play.yml"
    play.write_text(yaml.safe_dump([{
        "hosts": "localhost", "connection": "local", "gather_facts": False, "tasks": [task],
        "vars": {"ansible_python_interpreter": sys.executable,
                 "ollama_install_url": f"http://127.0.0.1:{server.server_port}/install.sh",
                 "ollama_installed": {"results": [{"stat": {"exists": False}}]}},
    }]))
    result = subprocess.run(["ansible-playbook", "-i", "localhost,", str(play)],
                            capture_output=True, text=True, timeout=60, check=False)
    server.shutdown()
    assert (result.returncode == 0) is accepted, result.stdout + result.stderr
    assert target.exists() is accepted
