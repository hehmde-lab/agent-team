"""Trace skill helpers with a fake Docker client. No daemon or credentials needed."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / ".agents" / "skills"
BUILD = SKILLS / "docker-build-strategies/scripts/verify-build.sh"
COMPOSE = SKILLS / "docker-compose-patterns/scripts/verify-compose.sh"


class DockerSkills(unittest.TestCase):
    def trace(self, helper, *args, docker_status=0, expected=0):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            docker = root / "docker"
            docker.write_text(
                f"#!{sys.executable}\n"
                "import json, sys\n"
                "with open('calls', 'a') as out:\n"
                "    print(json.dumps(sys.argv[1:]), file=out)\n"
                f"sys.exit({docker_status})\n"
            )
            docker.chmod(0o700)
            result = subprocess.run(
                ["/bin/bash", helper, *args],
                cwd=root,
                env={"PATH": directory},
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, expected, result.stderr)
            log = root / "calls"
            if not log.exists():
                return []
            return [json.loads(line) for line in log.read_text().splitlines()]

    def test_compose_default(self):
        self.assertEqual(self.trace(COMPOSE), [["compose", "config", "--quiet"]])

    def test_effective_compose_inputs_in_launch_order(self):
        args = [
            "-f",
            "docker-compose.yml",
            "-f",
            "compose.local.yaml",
            "--env-file",
            "local settings.env",
            "--profile",
            "dev",
            "--project-directory",
            "app directory",
        ]
        self.assertEqual(
            self.trace(COMPOSE, *args), [["compose", *args, "config", "--quiet"]]
        )

    def test_custom_build_context_and_dockerfile(self):
        calls = self.trace(
            BUILD, "--context", "web app", "-f", "ops/web.Dockerfile", "sample"
        )
        self.assertEqual(
            calls[0], ["build", "-f", "ops/web.Dockerfile", "-t", "sample", "web app"]
        )
        self.assertEqual(
            [call[:2] for call in calls[1:]],
            [["images", "sample"], ["inspect", "sample"]],
        )

    def test_help_and_invalid_options_never_run_docker(self):
        for helper in (COMPOSE, BUILD):
            self.assertEqual(self.trace(helper, "--help"), [])
            self.assertEqual(self.trace(helper, "-f", expected=2), [])
        for args in [("up",), ("-f", "base.yml", "down"), ("--profile", "--help")]:
            self.assertEqual(self.trace(COMPOSE, *args, expected=2), [])
        self.assertEqual(self.trace(BUILD, "--push", expected=2), [])

    def test_failures_propagate_and_stop(self):
        for helper in (BUILD, COMPOSE):
            calls = self.trace(helper, docker_status=17, expected=17)
            self.assertEqual(len(calls), 1)
