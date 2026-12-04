import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ControlledSourceTests(unittest.TestCase):
    def test_docker_build_uses_checked_out_source(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        self.assertIn("COPY . /opt/hermes/repo", dockerfile)
        self.assertNotIn("git clone", dockerfile)
        self.assertIn("COPY railway-runtime-seeds/ /opt/hermes-runtime-seeds/", dockerfile)

    def test_source_provenance_matches_docker_ref(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        match = re.search(r"^ARG HERMES_REF=(\S+)$", dockerfile, re.MULTILINE)
        self.assertIsNotNone(match)
        provenance = json.loads((ROOT / "railway-source.json").read_text())
        self.assertEqual(provenance["upstream"]["ref"], match.group(1))
        self.assertRegex(provenance["upstream"]["commit"], r"^[0-9a-f]{40}$")
        self.assertRegex(provenance["railway_template"]["commit"], r"^[0-9a-f]{40}$")

    def test_runtime_seeds_are_first_boot_only(self):
        start = (ROOT / "start.sh").read_text()
        self.assertIn("/opt/hermes-runtime-seeds", start)
        self.assertIn("[ ! -f /data/.hermes/config.yaml ]", start)
        self.assertIn("[ ! -f /data/.hermes/SOUL.md ]", start)
        self.assertIn('[ -e "$target" ] || cp', start)

    def test_runtime_seeds_do_not_contain_secret_shaped_values(self):
        pattern = re.compile(
            r"(sk-[A-Za-z0-9_\.-]{8,}|fc-[A-Za-z0-9]{8,}|ghp_[A-Za-z0-9]{8,}|"
            r"ak_live_[A-Za-z0-9_\-]{8,}|keen_[A-Za-z0-9]{8,}|eyJ[A-Za-z0-9_\-.]{20,}|"
            r"\b\d{8,11}:[A-Za-z0-9_\-]{20,})"
        )
        for path in (ROOT / "railway-runtime-seeds").rglob("*"):
            if path.is_file():
                self.assertIsNone(pattern.search(path.read_text(errors="ignore")), str(path))

    def test_github_actions_are_railway_validation_only(self):
        workflows = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
        self.assertEqual([path.name for path in workflows], ["railway-validation.yml"])
        workflow = workflows[0].read_text()
        self.assertIn("runs-on: ubuntu-latest", workflow)
        self.assertNotIn("blacksmith-", workflow)
        self.assertIn("python -m unittest discover -s railway_tests -v", workflow)
        self.assertIn("docker build --check .", workflow)

    def test_admin_password_is_required_and_never_logged(self):
        env = os.environ.copy()
        env.pop("ADMIN_PASSWORD", None)
        missing = subprocess.run(
            [sys.executable, "-c", "import server"],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("ADMIN_PASSWORD must be set", missing.stderr)

        env["ADMIN_PASSWORD"] = "test-password"
        configured = subprocess.run(
            [sys.executable, "-c", "import server"],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(configured.returncode, 0, configured.stderr)
        self.assertNotIn("test-password", configured.stdout + configured.stderr)


if __name__ == "__main__":
    unittest.main()
