"""Guards that README.md states the upstream pin recorded in railway-source.json.

README.md renders the vendored-upstream version and commit from that pin through
scripts/gen_readme_provenance.py. These tests fail when the rendered claim drifts
from the recorded pin, or when a hand-written version/commit creeps back in.
"""

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "gen_readme_provenance.py"
SOURCE = ROOT / "railway-source.json"
README = ROOT / "README.md"
SHA40 = re.compile(r"\b[0-9a-f]{40}\b")


def load_helper():
    spec = importlib.util.spec_from_file_location("gen_readme_provenance", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ReadmeProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helper = load_helper()
        provenance = json.loads(SOURCE.read_text(encoding="utf-8"))
        cls.pin = provenance["upstream"]
        cls.template_commit = provenance["railway_template"]["commit"]
        cls.readme = README.read_text(encoding="utf-8")

    def test_readme_provenance_block_matches_recorded_pin(self):
        self.assertEqual(self.helper.render(self.readme, self.pin), self.readme)
        # The claim appears in the intro and in "Updating Hermes"; both render.
        self.assertEqual(len(self.helper.BLOCK.findall(self.readme)), 2)

    def test_readme_links_the_recorded_upstream_repo(self):
        self.assertIn(f"]({self.pin['repo']})", self.readme)

    def test_readme_states_the_branch_and_full_commit_not_a_release_tag(self):
        self.assertIn(f"`{self.pin['ref']}` at `{self.pin['commit']}`", self.readme)
        self.assertNotRegex(self.readme, r"`v0\.\d+\.\d+`")

    def test_readme_carries_no_unrecorded_upstream_sha(self):
        found = set(SHA40.findall(self.readme))
        recorded = {self.pin["commit"], self.template_commit}
        self.assertEqual(found - recorded, set())
        self.assertTrue(recorded <= found)

    def test_check_reports_drift_and_rewrites_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            readme = Path(tmp) / "README.md"
            source = Path(tmp) / "railway-source.json"
            shutil.copyfile(README, readme)
            provenance = json.loads(SOURCE.read_text(encoding="utf-8"))
            provenance["upstream"]["version"] = "0.0.0+main.deadbeef"
            provenance["upstream"]["commit"] = "d" * 40
            source.write_text(json.dumps(provenance), encoding="utf-8")

            self.assertEqual(len(self.helper.check(readme, source)), 1)

            drifted = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--check",
                    "--readme",
                    str(readme),
                    "--source",
                    str(source),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(drifted.returncode, 1, drifted.stderr)
            self.assertIn("does not match the pin", drifted.stderr)

            repaired = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--readme",
                    str(readme),
                    "--source",
                    str(source),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(repaired.returncode, 0, repaired.stderr)
            self.assertEqual(self.helper.check(readme, source), [])
            self.assertIn(
                "version `0.0.0+main.deadbeef`",
                readme.read_text(encoding="utf-8"),
            )

    def test_checked_in_readme_passes_the_cli_check(self):
        checked = subprocess.run(
            [sys.executable, str(SCRIPT), "--check"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(checked.returncode, 0, checked.stderr)


if __name__ == "__main__":
    unittest.main()
