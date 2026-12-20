"""Exercise verification planning without requiring Docker, credentials or a cluster."""

import contextlib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from lab import infra


class InfrastructureTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.files = set()
        self.enterContext(
            patch.dict(
                os.environ,
                COMPOSE_FILE="",
                LAB_PLATFORM_ROOT=str(self.root / "provider"),
            )
        )

    def add(self, file, content=""):
        self.files.add(Path(file))
        target = self.root / file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def plan(self, profile):
        return [
            c for c in infra.discover(self.root, self.files) if c.profile == profile
        ]

    def test_compose_local_and_explicit_order(self):
        self.add("docker-compose.yml")
        self.add("compose.local.yaml")
        self.add(".env.example")
        [check] = self.plan("compose")
        self.assertEqual(
            check.argv[-8:],
            (
                "--env-file",
                ".env.example",
                "-f",
                "docker-compose.yml",
                "-f",
                "compose.local.yaml",
                "config",
                "--quiet",
            ),
        )
        os.environ["COMPOSE_FILE"] = "docker-compose.yml"
        self.assertNotIn("compose.local.yaml", self.plan("compose")[0].argv)
        os.environ["COMPOSE_FILE"] += os.pathsep + "missing.yaml"
        self.assertTrue(self.plan("compose")[0].reason)

    def test_custom_build_layout_and_prebuilt_images(self):
        self.add(
            "platform-values.yaml",
            """components:
  api:
    build: { context: services, dockerfile: packaging/service }
  prebuilt:
    build: { enabled: false }
""",
        )
        self.add("services/application.py")
        self.add("packaging/service")
        [check] = self.plan("docker")
        self.assertEqual(check.component, Path("packaging"))
        self.assertEqual(check.argv[0], "hadolint")
        self.assertIn("LAB_PLATFORM_ROOT", self.plan("platform")[0].reason)
        self.add("provider/helm/application/Chart.yaml")
        with patch("lab.infra.shutil.which", return_value=None):
            self.assertIn("helm", self.plan("platform")[0].reason)
        with patch("lab.infra.shutil.which", return_value="/bin/helm"):
            self.assertIn("contract", self.plan("platform")[0].argv)

    def test_compose_requires_a_choice_between_multiple_bases(self):
        self.add("compose.yaml")
        self.add("docker-compose.yml")
        self.assertIn("COMPOSE_FILE", self.plan("compose")[0].reason)
        os.environ["COMPOSE_FILE"] = "compose.yaml"
        self.assertFalse(self.plan("compose")[0].reason)

    def test_plugin_fallback_without_running_docker(self):
        self.add("compose.yaml")
        self.add("docker-config/cli-plugins/docker-compose")
        os.environ["DOCKER_CONFIG"] = str(self.root / "docker-config")
        (self.root / "docker-config/cli-plugins/docker-compose").chmod(0o755)
        with patch(
            "lab.infra.shutil.which",
            side_effect={"docker-compose": None, "docker": "/usr/bin/docker"}.get,
        ):
            self.assertEqual(self.plan("compose")[0].argv[:2], ("docker", "compose"))

    def test_invalid_declarations_are_blocking(self):
        for value in (
            "{}",
            "components: [",
            "components: {api: {}}",
            "components: {api: {build: {context: ..}}}",
            "components: {api: {build: {enabled: 'false'}}}",
        ):
            with self.subTest(value=value):
                self.add("platform-values.yaml", value)
                self.assertTrue(self.plan("platform")[0].reason)

    def test_samples_are_exempt_but_skill_scripts_are_checked(self):
        self.add(".agents/skills/tool/assets/Dockerfile.go")
        self.add(".agents/skills/tool/scripts/example.sh")
        self.assertFalse(self.plan("docker"))
        shell = self.plan("shell")
        self.assertEqual(
            {check.stage for check in shell}, {"format", "format:check", "lint"}
        )
        for check in shell:
            self.assertTrue(check.argv[-1].endswith("example.sh"))
            self.assertEqual("-w" in check.argv, check.stage == "format")

    def test_changed_shell_file_loses_format_exemption(self):
        self.add("deploy.sh")
        self.add(
            ".lab-format-baseline.json",
            json.dumps({"deploy.sh": hashlib.sha256(b"").hexdigest()}),
        )
        self.assertEqual({c.stage for c in self.plan("shell")}, {"lint", "format"})
        self.add("deploy.sh", "#!/bin/bash\n")
        self.assertIn("format:check", {c.stage for c in self.plan("shell")})

    def test_render_requires_workloads_and_checks_expected_denial(self):
        self.add("platform-values.yaml", "components: {api: {}}")
        rendered = """kind: Deployment
metadata: {name: example-api, namespace: example}
---
kind: Service
metadata: {name: example-api, namespace: example}
"""
        with (
            contextlib.chdir(self.root),
            patch("lab.infra._helm", side_effect=["", rendered, ""]) as helm,
        ):
            infra.contract("chart")
            self.assertTrue(helm.call_args.kwargs["reject"])
        with contextlib.chdir(self.root), patch("lab.infra._helm", return_value=""):
            with self.assertRaisesRegex(ValueError, "Missing Deployment"):
                infra.contract("chart")

    def test_scheduled_component_requires_a_matching_cronjob_only(self):
        self.add(
            "platform-values.yaml",
            """components:
  cleanup:
    cronJob: {schedule: '0 3 * * *', timeZone: Etc/UTC}
""",
        )
        rendered = """kind: CronJob
metadata: {name: example-cleanup, namespace: example}
spec: {schedule: '0 3 * * *', timeZone: Etc/UTC}
"""
        with contextlib.chdir(self.root), patch("lab.infra._helm") as helm:
            helm.return_value = rendered
            infra.contract("chart")
            for kind in ("Deployment", "Service"):
                helm.return_value = rendered.replace("CronJob", kind)
                with self.assertRaisesRegex(ValueError, "Missing CronJob"):
                    infra.contract("chart")
                helm.return_value += "---\n" + rendered
                with self.assertRaisesRegex(ValueError, "Unexpected " + kind):
                    infra.contract("chart")
            helm.return_value = rendered.replace("Etc/UTC", "Europe/Kyiv")
            with self.assertRaisesRegex(ValueError, "Incorrect CronJob schedule"):
                infra.contract("chart")

    def test_offline_render_excludes_guarded_bootstrap_and_registration(self):
        self.add(
            "platform-values.yaml",
            """components:
  api:
    config: {uses: [database, bootstrap, gateway]}
  worker:
    config: {uses: [bootstrap]}
gateway:
  registration: {enabled: true}
  mobile: {enabled: true}
  routes: [{component: api, type: api, path: /api}]
""",
        )
        rendered = "---\n".join(
            f"kind: {kind}\nmetadata: {{name: example-{component}, namespace: example}}\n"
            for component in ("api", "worker")
            for kind in ("Deployment", "Service")
        )
        with (
            contextlib.chdir(self.root),
            patch("lab.infra._helm", side_effect=["", "", rendered, "", ""]) as helm,
        ):
            infra.contract("chart")
        guard, lint, render, *denials = helm.call_args_list
        self.assertIn(
            "platform bootstrap admission protection is unavailable",
            guard.kwargs["reject"],
        )
        self.assertNotIn("--set-json", guard.args)
        self.assertNotIn("gateway.mobile.enabled=false", " ".join(guard.args))
        for call in (lint, render, *denials):
            self.assertIn("gateway.mobile.enabled=false", " ".join(call.args))
            self.assertIn(
                'components.api.config.uses=["database", "gateway"]', call.args
            )
            self.assertIn("components.worker.config.uses=[]", call.args)
            self.assertIn("gateway.origin=https://portal.example.ts.net", call.args)

    def test_offline_check_detects_charts_that_ignore_base_paths(self):
        self.add(
            "platform-values.yaml",
            """components: {reports: {}}
gateway:
  registration: {enabled: true}
  basePath: /reports
  routes:
    - {component: reports, type: ui}
""",
        )
        rendered = """kind: Deployment
metadata: {name: example-reports, namespace: example}
---
kind: Service
metadata: {name: example-reports, namespace: example}
"""

        def legacy_chart(args, **kwargs):
            if "platformBootstrap.administratorSubject=invalid" in args:
                error = "platform administrator subject must come from platform configuration"
            elif any("gateway.registration.enabled=false" in arg for arg in args):
                return subprocess.CompletedProcess(args, 0, rendered, "")
            else:
                error = "application registration requires an installed platform registration guard"
            return subprocess.CompletedProcess(args, 1, "", error)

        with (
            contextlib.chdir(self.root),
            patch("lab.infra.subprocess.run", side_effect=legacy_chart),
            self.assertRaisesRegex(ValueError, "gateway.basePath"),
        ):
            infra.contract("chart")

    def test_icon_uses_chart_path_and_temporary_values(self):
        self.add("chart/values.yaml", "gateway: {icon: ./platform-icon.png}")
        self.add("platform-values.yaml", "components: {}")
        with contextlib.chdir(self.root):
            self.assertIsNone(infra._icon_override("chart", {}))
            self.add("platform-icon.png", "abc")
            overrides = []

            def render(*args, **kwargs):
                path = Path(args[args.index("platform-values.yaml") + 2])
                overrides.append(path)
                self.assertEqual(
                    json.loads(path.read_text()),
                    {"gateway": {"icon": None, "iconPng": "YWJj"}},
                )
                return ""

            with patch("lab.infra._helm", side_effect=render):
                infra.contract("chart")
            self.assertTrue(overrides)
            self.assertFalse(overrides[0].exists())

    def test_icon_overrides_and_legacy_input(self):
        with contextlib.chdir(self.root):
            self.add("assets/mark.v2.png", "test")
            self.assertEqual(
                infra._icon_override("chart", {"icon": "./assets/mark.v2.png"}),
                {"icon": None, "iconPng": "dGVzdA=="},
            )
            self.assertIsNone(infra._icon_override("chart", {"iconPng": "YWJj"}))
            self.assertEqual(
                infra._icon_override("chart", {"icon": ""}),
                {"icon": None, "iconPng": ""},
            )
            for bad in (
                {"icon": "./platform-icon.png"},
                {"icon": "../outside.png"},
                {"icon": "https://example.com/icon.png"},
                {"icon": "assets/mark.v2.png", "iconPng": "YWJj"},
                {"icon": False},
            ):
                with (
                    self.subTest(bad=bad),
                    self.assertRaisesRegex(ValueError, "gateway.icon"),
                ):
                    infra._icon_override("chart", bad)

    def test_old_gateway_route_map_is_rejected_before_rendering(self):
        self.add("platform-values.yaml", "gateway: {routes: {paths: []}}")
        with (
            contextlib.chdir(self.root),
            patch("lab.infra._helm", return_value="") as helm,
        ):
            with self.assertRaisesRegex(ValueError, "gateway.routes must be a list"):
                infra.contract("chart")
            helm.assert_not_called()

    def test_activation_needs_policy_before_offline_overrides(self):
        self.add(
            "platform-values.yaml",
            "gateway: {registration: {enabled: true}, routesEnabled: true}",
        )
        with (
            contextlib.chdir(self.root),
            patch("lab.infra._helm", return_value="") as helm,
        ):
            with self.assertRaisesRegex(ValueError, "verified policy"):
                infra.contract("chart")
            helm.assert_not_called()

    def test_arbitrary_helm_failure_is_not_a_verified_rejection(self):
        result = subprocess.CompletedProcess(
            [], 1, "private output", "unexpected error"
        )
        with patch("lab.infra.subprocess.run", return_value=result):
            with self.assertRaisesRegex(
                ValueError, "Expected offline Helm rejection"
            ) as error:
                infra._helm("template", "example", ".", reject=("guard missing",))
            self.assertNotIn("private", str(error.exception))

    def test_missing_gateway_registration_rejected_before_overrides(self):
        self.add("platform-values.yaml", "gateway: {automaticReconciliation: true}")
        with contextlib.chdir(self.root), patch("lab.infra._helm") as helm:
            with self.assertRaisesRegex(ValueError, "require registration"):
                infra.contract("chart")
            helm.assert_not_called()
