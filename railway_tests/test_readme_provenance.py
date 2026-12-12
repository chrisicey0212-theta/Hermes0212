"""Guards that README.md states the upstream pin recorded in railway-source.json.

README.md renders the vendored-upstream version and commit from that pin through
scripts/gen_readme_provenance.py. These tests fail when a rendered block drifts
from the recorded pin, when any 40-hex SHA other than the recorded ones appears
anywhere in README, and when a damaged marker pair would make the generator
rewrite (and truncate) the file.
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


def run_cli(
    readme: Path, source: Path, check: bool = False
) -> subprocess.CompletedProcess:
    argv = [
        sys.executable,
        str(SCRIPT),
        "--readme",
        str(readme),
        "--source",
        str(source),
    ]
    return subprocess.run(
        [*argv[:2], *(["--check"] if check else []), *argv[2:]],
        capture_output=True,
        text=True,
        check=False,
    )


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

    def test_damaged_markers_are_refused_before_any_rewrite(self):
        # Both mutations used to be accepted: the unanchored block regex
        # rendered whatever it could still pair, and rewriting the file dropped
        # everything else ("Updating Hermes" included). The generator must now
        # refuse the file in both modes and leave it byte-identical.
        first_end = self.readme.index(self.helper.END)
        missing_end = (
            self.readme[:first_end] + self.readme[first_end + len(self.helper.END) :]
        )
        second_begin = self.readme.index(self.helper.BEGIN, first_end)
        stray_begin = (
            self.readme[:second_begin]
            + self.helper.BEGIN
            + "\n"
            + self.readme[second_begin:]
        )

        cases = {
            "one end marker removed": missing_end,
            "stray begin marker": stray_begin,
        }
        for label, damaged in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                readme = Path(tmp) / "README.md"
                readme.write_text(damaged, encoding="utf-8")
                before = readme.read_bytes()

                for check in (False, True):
                    result = run_cli(readme, SOURCE, check=check)
                    self.assertEqual(
                        result.returncode, 2, f"{label}/{check}: {result.stderr}"
                    )
                    self.assertIn("damaged upstream-pin markers", result.stderr, label)
                    self.assertNotIn(
                        "run: python3 scripts/gen_readme_provenance.py",
                        result.stderr,
                        label,
                    )
                    self.assertNotIn("Traceback", result.stderr, label)
                self.assertEqual(readme.read_bytes(), before, label)
                self.assertEqual(
                    len(damaged.splitlines()), len(before.decode().splitlines())
                )

    def test_tag_shaped_ref_is_refused(self):
        # A tag-shaped ref trips template_helpers/build_hermes_image.py's
        # expected_sqlite/base_version assertions, so it must not render.
        with tempfile.TemporaryDirectory() as tmp:
            readme = Path(tmp) / "README.md"
            source = Path(tmp) / "railway-source.json"
            shutil.copyfile(README, readme)
            provenance = json.loads(SOURCE.read_text(encoding="utf-8"))
            provenance["upstream"]["ref"] = "v1.0.2"
            source.write_text(json.dumps(provenance), encoding="utf-8")
            before = readme.read_bytes()

            for check in (False, True):
                result = run_cli(readme, source, check=check)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("tag-shaped", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(readme.read_bytes(), before)

    def test_unusable_pin_exits_two_without_a_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            readme = Path(tmp) / "README.md"
            source = Path(tmp) / "railway-source.json"
            shutil.copyfile(README, readme)
            before = readme.read_bytes()
            cases = {
                "upstream missing": {"schema": 1},
                "short commit": {"upstream": {**self.pin, "commit": "8fc03744"}},
                "blank ref": {"upstream": {**self.pin, "ref": " "}},
            }
            for label, payload in cases.items():
                with self.subTest(label):
                    source.write_text(json.dumps(payload), encoding="utf-8")
                    for check in (False, True):
                        result = run_cli(readme, source, check=check)
                        self.assertEqual(
                            result.returncode, 2, f"{label}: {result.stderr}"
                        )
                        self.assertIn("error:", result.stderr, label)
                        self.assertNotIn("Traceback", result.stderr, label)
            self.assertEqual(readme.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
