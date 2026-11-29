import unittest
from importlib.resources import files
from pathlib import Path


class PackagingTest(unittest.TestCase):
    def test_packaged_skill_matches_agent_skill_copy(self):
        root = Path(__file__).resolve().parents[1]
        agent_copy = root / ".agents/skills/parallel-general-research/SKILL.md"
        self.assertEqual(
            files("gksa").joinpath("SKILL.md").read_text(encoding="utf-8"),
            agent_copy.read_text(encoding="utf-8"),
        )

    def test_packaged_references_match_agent_skill_copies(self):
        root = Path(__file__).resolve().parents[1]
        agent_references = root / ".agents/skills/parallel-general-research/references"
        packaged_references = files("gksa").joinpath("references")
        expected = {path.name: path.read_bytes() for path in agent_references.glob("*.md")}
        self.assertTrue(expected)
        self.assertEqual(
            {path.name: path.read_bytes() for path in packaged_references.iterdir()
             if path.name.endswith(".md")},
            expected,
        )
