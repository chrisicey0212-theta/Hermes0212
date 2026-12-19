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
VERCEL_PROVIDER = "custom:https---ai-gateway-vercel-sh-v1"

# name -> (provider, model, reasoning_effort or None)
EXPECTED_SEATS = {
    "editor": (OPERATOR_PROVIDER, "deepseek-v4.1-flash-1017", "xhigh"),
    "planner": (OPERATOR_PROVIDER, "qwen4-max", None),
    "deep": (OPERATOR_PROVIDER, "glm-5.4", "high"),
    "frontier": (OPERATOR_PROVIDER, "qwen4-max", None),
    # The default sub-agent seat is the one route that leaves the Token Plan:
    # fan-out traffic is the bulk of the spend, so it bills against Vercel.
    "flash": (VERCEL_PROVIDER, "deepseek/deepseek-v4.1-flash-1214", "high"),
}


class SeedDelegationRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = yaml.safe_load(SEED_CONFIG.read_text(encoding="utf-8"))
        cls.delegation = cls.config["delegation"]
        cls.model_map = cls.delegation["backends"]["model_map"]

    def test_main_agent_runs_qwen4_max(self):
        self.assertEqual(self.config["model"]["default"], "qwen4-max")
        self.assertEqual(self.config["model"]["provider"], OPERATOR_PROVIDER)

    def test_moa_off_with_default_preset_preserved(self):
        # Off, but switchable: the stored preset must survive a re-seed.
        moa = self.config["moa"]
        self.assertIs(moa["enabled"], False)
        self.assertEqual(moa["active_preset"], "")
        self.assertIn("default", moa["presets"])

    def test_backend_is_model_map(self):
        # The plugin backend, not the legacy "default" seat keys.
        self.assertEqual(self.delegation["backend"], "model_map")

    def test_default_seat_is_flash(self):
        self.assertEqual(self.model_map["default"], "flash")

    def test_five_seats_route_to_their_configured_providers(self):
        options = self.model_map["options"]
        self.assertEqual([option["name"] for option in options], list(EXPECTED_SEATS))
        for option in options:
            provider, model, effort = EXPECTED_SEATS[option["name"]]
            self.assertEqual(option["provider"], provider, option["name"])
            self.assertEqual(option["model"], model, option["name"])
            self.assertEqual(option.get("reasoning_effort"), effort, option["name"])

    def test_every_seat_provider_is_declared(self):
        # A seat naming an undeclared custom provider fails closed on a fresh
        # volume, which is the exact recovery path this seed exists for.
        declared = {entry["name"] for entry in self.config["custom_providers"]}
        for option in self.model_map["options"]:
            self.assertIn(option["provider"].removeprefix("custom:"), declared, option["name"])

    def test_per_role_reasoning_effort_overrides(self):
        for role in ("editor", "codex", "claude", "deep"):
            self.assertEqual(self.model_map[role]["reasoning_effort"], "high", role)

    def test_no_stale_legacy_routing_keys(self):
        # `delegation.model_map` (pre-plugin shape) and a literal
        # `backends.model_map.options[4]` key are leftovers from editing the
        # live config by path; neither is read by the model_map backend.
        self.assertNotIn("model_map", self.delegation)
        self.assertNotIn("options[4]", self.model_map)


if __name__ == "__main__":
    unittest.main()
