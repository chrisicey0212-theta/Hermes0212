import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

from ruamel.yaml import YAML


ROOT = Path(__file__).resolve().parents[1]


class ControlledSourceTests(unittest.TestCase):
    def test_docker_build_uses_checked_out_source(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        self.assertIn("COPY . /opt/hermes/repo", dockerfile)
        self.assertNotIn("git clone", dockerfile)
        self.assertIn("COPY railway-runtime-seeds/ /opt/hermes-runtime-seeds/", dockerfile)
        self.assertIn("SQLite 3.53.4", dockerfile)
        self.assertNotIn("SQLite3.53.1", dockerfile)
        self.assertIn("ARG SQLITE_AUTOCONF_VERSION=3530400", dockerfile)
        self.assertIn("ARG SQLITE_SHA256=0e9483900e92cd5de8fd48d16bf9200145a61f7fd5be542a5ac81d8a9516eb9c", dockerfile)

    def test_source_provenance_matches_docker_ref(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        match = re.search(r"^ARG HERMES_REF=(\S+)$", dockerfile, re.MULTILINE)
        self.assertIsNotNone(match)
        provenance = json.loads((ROOT / "railway-source.json").read_text())
        self.assertEqual(provenance["upstream"]["ref"], match.group(1))
        # A tag-shaped ref (v1.0.2) would trip the release assertions in
        # template_helpers/build_hermes_image.py (expected_sqlite/base_version);
        # this deployment pins a branch plus a full commit.
        self.assertNotRegex(provenance["upstream"]["ref"], r"^v\d")
        self.assertRegex(provenance["upstream"]["commit"], r"^[0-9a-f]{40}$")
        self.assertRegex(provenance["railway_template"]["commit"], r"^[0-9a-f]{40}$")

    def test_operator_owned_runtime_seeds_never_clobber_volume_state(self):
        start = (ROOT / "start.sh").read_text()
        self.assertIn("/opt/hermes-runtime-seeds", start)
        self.assertIn("[ ! -f /data/.hermes/config.yaml ]", start)
        self.assertIn("sync_operator_seeds.py", start)
        self.assertIn("/opt/hermes-runtime-seeds /data/.hermes", start)
        self.assertIn('[ -e "$target" ] || cp', start)

    def test_runtime_seeds_do_not_contain_secret_shaped_values(self):
        pattern = re.compile(
            r"(\bsk-[A-Za-z0-9_\.-]{8,}|fc-[A-Za-z0-9]{8,}|ghp_[A-Za-z0-9]{8,}|"
            r"ak_live_[A-Za-z0-9_\-]{8,}|keen_[A-Za-z0-9]{8,}|eyJ[A-Za-z0-9_\-\.]{20,}|"
            r"\b\d{8,11}:[A-Za-z0-9_\-]{20,})"
        )
        # Documentation placeholders shipped inside operator skill seeds. Exact
        # matches only: any other key-shaped token still fails the gate.
        placeholders = {"sk-" + "your-key-here", "sk-" + "x" * 20, "ghp_" + "x" * 20,
                        "sk-" + "sp-xxxxx", "sk-" + "ws-xxxxx"}
        for path in (ROOT / "railway-runtime-seeds").rglob("*"):
            if path.is_file():
                text = path.read_text(errors="ignore")
                hits = [m for m in pattern.finditer(text) if m.group(0) not in placeholders]
                self.assertEqual(hits, [], str(path))

    def test_runtime_seed_provider_policy_and_model_routing(self):
        config = YAML(typ="safe").load((ROOT / "railway-runtime-seeds" / "config.yaml").read_text())

        active_strings = []
        def collect(value):
            if isinstance(value, dict):
                for key, child in value.items():
                    active_strings.append(str(key))
                    collect(child)
            elif isinstance(value, list):
                for child in value:
                    collect(child)
            elif isinstance(value, str):
                active_strings.append(value)

        collect(config)
        active_text = "\n".join(active_strings).lower()
        for banned in ("openrouter", "openai-codex", "claude-opus-5.5"):
            self.assertNotIn(banned, active_text)

        self.assertEqual(config["model"]["default"], "qwen4-max")
        self.assertEqual(
            config["model"]["provider"],
            "custom:https---token-plan-maas-qwencloudapi-com-compatible-mode-v1",
        )
        self.assertEqual(
            [provider["name"] for provider in config["custom_providers"]],
            [
                "https---token-plan-maas-qwencloudapi-com-compatible-mode-v1",
                "https---ai-gateway-vercel-sh-v1",
            ],
        )
        self.assertEqual(config["fallback_providers"], [{"provider": "deepseek", "model": "deepseek-flash"}])

        model_map = config["delegation"]["backends"]["model_map"]
        self.assertEqual(config["delegation"]["backend"], "model_map")
        self.assertEqual(model_map["default"], "flash")
        routes = {route["name"]: route for route in model_map["options"]}
        self.assertEqual(
            routes["flash"]["provider"],
            "custom:https---ai-gateway-vercel-sh-v1",
        )
        self.assertEqual(routes["flash"]["model"], "deepseek/deepseek-v4.1-flash-1214")

        allowed_auxiliary_models = {"deepseek-v4.1-flash-1017", "qwen3.8-flash"}
        self.assertTrue(config["auxiliary"])
        for task, route in config["auxiliary"].items():
            self.assertEqual(
                route["provider"],
                "custom:https---token-plan-maas-qwencloudapi-com-compatible-mode-v1",
                task,
            )
            self.assertIn(route["model"], allowed_auxiliary_models, task)

    def test_github_actions_are_railway_validation_only(self):
        workflows = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
        self.assertEqual([path.name for path in workflows], ["railway-validation.yml"])
        workflow = workflows[0].read_text()
        self.assertIn("runs-on: ubuntu-latest", workflow)
        self.assertNotIn("blacksmith-", workflow)
        self.assertIn("python -m unittest discover -s railway_tests -v", workflow)
        self.assertIn("docker build --check .", workflow)
        self.assertIn("docker build -t hermes-railway:ci .", workflow)

    def test_login_cookie_is_secure_httponly_lax(self):
        server = (ROOT / "server.py").read_text()
        cookie = re.search(r"resp\.set_cookie\((.*?)\)\s*\n\s*return resp", server, re.DOTALL)
        self.assertIsNotNone(cookie)
        self.assertIn("secure=True", cookie.group(1))
        self.assertIn("httponly=True", cookie.group(1))
        self.assertIn('samesite="lax"', cookie.group(1))
        self.assertIn('path="/"', cookie.group(1))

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
