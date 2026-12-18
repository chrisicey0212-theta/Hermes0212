"""Guard: the boot-seed config carries the operator's live delegation routing.

Fresh-volume recovery seeds railway-runtime-seeds/config.yaml. If the delegation
backend or any of its five seats drift back to an upstream example route, a new
volume silently loses the operator's routing even though the image builds and
every other seed test still passes.
"""

from __future__ import annotations

import unittest
from pathlib import Path

import hermes_yaml as yaml

ROOT = Path(__file__).resolve().parents[1]
SEED_CONFIG = ROOT / "railway-runtime-seeds" / "config.yaml"

OPERATOR_PROVIDER = "custom:https---token-plan-maas-qwencloudapi-com-compatible-mode-v1"

# name -> (model, reasoning_effort or None)
EXPECTED_SEATS = {
    "editor": ("deepseek-v4.1-flash-1017", "xhigh"),
    "planner": ("qwen4-max", None),
    "deep": ("glm-5.4", "high"),
    "frontier": ("qwen4-max", None),
    "flash": ("deepseek-v4.1-flash-1214", "high"),
}


class SeedDelegationRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.delegation = yaml.safe_load(SEED_CONFIG.read_text(encoding="utf-8"))["delegation"]
        cls.model_map = cls.delegation["backends"]["model_map"]

    def test_backend_is_model_map(self):
        # The plugin backend, not the legacy "default" seat keys.
        self.assertEqual(self.delegation["backend"], "model_map")

    def test_default_seat_is_flash(self):
        self.assertEqual(self.model_map["default"], "flash")

    def test_five_seats_route_to_operator_provider(self):
        options = self.model_map["options"]
        self.assertEqual([option["name"] for option in options], list(EXPECTED_SEATS))
        for option in options:
            model, effort = EXPECTED_SEATS[option["name"]]
            self.assertEqual(option["provider"], OPERATOR_PROVIDER, option["name"])
            self.assertEqual(option["model"], model, option["name"])
            self.assertEqual(option.get("reasoning_effort"), effort, option["name"])

    def test_per_role_reasoning_effort_overrides(self):
        for role in ("editor", "codex", "claude", "deep"):
            self.assertEqual(self.model_map[role]["reasoning_effort"], "high", role)


if __name__ == "__main__":
    unittest.main()
