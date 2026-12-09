"""Guard: the boot-seed config carries the v1.0.0 delegation/skills tuning.

Fresh-volume recovery seeds from railway-runtime-seeds/config.yaml; if these
keys drift back to upstream defaults the deployment silently loses its
subagent cost cap, crash continuation, and skill-index width.
"""

from __future__ import annotations

import unittest
from pathlib import Path

import hermes_yaml as yaml

ROOT = Path(__file__).resolve().parents[1]
SEED_CONFIG = ROOT / "railway-runtime-seeds" / "config.yaml"


class SeedTuningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = yaml.safe_load(SEED_CONFIG.read_text(encoding="utf-8"))

    def test_seed_config_parses(self):
        self.assertIsInstance(self.config, dict)

    def test_delegation_max_iterations_capped(self):
        # v1.0.0 removed the upstream 250-step default (unset = uncapped).
        self.assertEqual(self.config["delegation"]["max_iterations"], 100)

    def test_delegation_auto_resume_enabled(self):
        self.assertIs(self.config["delegation"]["auto_resume"], True)

    def test_skills_index_desc_limit_raised(self):
        self.assertEqual(self.config["skills"]["index_desc_limit"], 200)

    def test_main_agent_cap_unchanged(self):
        # The tuning touches delegation only; the main-agent budget stays 50.
        self.assertEqual(self.config["agent"]["max_iterations"], 50)


if __name__ == "__main__":
    unittest.main()
