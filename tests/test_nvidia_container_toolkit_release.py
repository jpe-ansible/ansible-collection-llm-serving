"""An unknown Debian release leaves the repository address empty and stops the role."""

import unittest
from pathlib import Path

import jinja2
import yaml

ROLE = Path(__file__).resolve().parents[1] / "roles/nvidia_container_toolkit"


class RepositoryAddress(unittest.TestCase):
    def setUp(self):
        defaults = yaml.safe_load((ROLE / "defaults/main.yml").read_text())
        self.default = defaults["nvidia_container_toolkit_repo_uri"]
        self.tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text())

    def address(self, facts):
        return jinja2.Environment().from_string(self.default).render(ansible_facts=facts)

    def test_only_an_unknown_release_stops_the_role(self):
        first = self.tasks[0]
        self.assertEqual(first["name"], "Assert the package repository is known")
        condition = jinja2.Environment().compile_expression(first["ansible.builtin.assert"]["that"])
        self.assertFalse(condition(nvidia_container_toolkit_repo_uri=self.address({})))
        known = self.address({"distribution_major_version": "13"})
        self.assertIn("/repos/debian13/x86_64/", known)
        self.assertTrue(condition(nvidia_container_toolkit_repo_uri=known))


if __name__ == "__main__":
    unittest.main()
