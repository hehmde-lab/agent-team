"""Black-box checks for scope, blocked prerequisites and actual exit status."""

from contextlib import chdir, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from lab import cli


class LabTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(chdir(directory))
        self.enterContext(patch.dict(os.environ, COMPOSE_FILE=""))
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")

    def git(self, *args):
        subprocess.run(["git", *args], check=True, capture_output=True)

    def put(self, name, content=""):
        target = Path(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        return target

    def invoke(self, *args, code=0):
        buf = io.StringIO()
        with redirect_stdout(buf):
            actual = cli.main([*args, "--json"])
        data = json.loads(buf.getvalue())
        self.assertEqual(actual, code, data)
        return data

    def app(self):
        scripts = {
            s: "echo " + s for s in ("format:check", "format", "lint", "test", "build")
        }
        scripts["build"] = "npm run typecheck && vite build"
        scripts["typecheck"] = "tsc --noEmit"
        self.put(
            "web/package.json",
            json.dumps(dict(scripts=scripts, dependencies={"react": "18"})),
        )
        self.put("web/tsconfig.json", "{}")
        Path("web/node_modules").mkdir()
        self.put("web/src/View.tsx")
        self.put("service/build.gradle")
        self.put("service/gradlew", "#!/bin/sh\ntouch ran\n").chmod(0o755)
        self.git("add", ".")
        self.git("commit", "-qm", "base")

    def test_plan_does_not_execute_or_format(self):
        self.app()
        result = self.invoke("verify", "--plan")
        self.assertEqual(result["status"], "planned")
        self.assertFalse(Path("service/ran").exists())
        checks = result["checks"]
        self.assertEqual(
            [c["stage"] for c in checks if c["profile"] == "react"],
            ["format:check", "lint", "test", "build"],
        )
        self.assertEqual(
            checks[-1]["command"],
            ["./gradlew", "--no-daemon", "spotlessCheck", "check", "test", "build"],
        )

    def test_windows_launchers_preserve_arguments_and_use_local_wrappers(self):
        folder = Path("service")
        self.put("service/gradlew.bat")
        self.assertEqual(
            cli.windows_command(folder, ("./gradlew", "test")),
            ((folder / "gradlew.bat").absolute().as_posix(), "test"),
        )
        self.assertEqual(
            cli.windows_command(folder, ("npm", "run", "build")),
            ("npm.cmd", "run", "build"),
        )
        self.assertEqual(cli.windows_command(folder, ("./mvnw",)), ("./mvnw",))

    def test_changed_handles_untracked_staged_committed_and_shared_paths(self):
        self.app()
        args = ("verify", "--changed", "--plan", "--base", "HEAD")
        self.put("web/src/Widget.tsx")
        self.assertEqual(self.invoke(*args)["scope"], "partial (web)")
        self.git("add", ".")
        self.assertEqual(self.invoke(*args)["scope"], "partial (web)")
        self.git("commit", "-qm", "component")
        self.assertEqual(self.invoke(*args[:-1], "HEAD~1")["scope"], "partial (web)")
        for ref in ("HEAD", "unknown"):
            self.assertTrue(self.invoke(*args[:-1], ref)["scope"].startswith("full"))
        self.put("web/package-lock.json", "{}")
        self.assertTrue(self.invoke(*args)["scope"].startswith("full"))
        Path("web/package-lock.json").unlink()
        Path("web/src/View.tsx").unlink()
        self.assertTrue(self.invoke(*args)["scope"].startswith("full"))
        self.put("shared.txt")
        self.assertTrue(self.invoke(*args)["scope"].startswith("full"))

    def test_empty_unknown_and_unconfigured_are_blocked(self):
        for name in (
            None,
            "service/src/Server.java",
            "tool/go.mod",
            "web/package.json",
        ):
            if name:
                self.put(name, "{}")
            result = self.invoke("verify", "--plan", code=2)
            self.assertEqual(result["status"], "blocked")
            if name:
                Path(name).unlink()

    def test_missing_build_tool_and_malformed_manifest(self):
        self.put("pom.xml")
        with patch("lab.cli.shutil.which", return_value=None):
            self.assertIn(
                "mvn", self.invoke("test", "--plan", code=2)["checks"][0]["reason"]
            )
        self.put("package.json", "{")
        self.assertEqual(
            self.invoke("verify", code=2)["checks"][0]["profile"], "discovery"
        )

    def test_go_module_checks_own_files_and_embedded_javascript(self):
        self.put("viewer/go.mod", "module example.invalid/viewer\n")
        self.put("viewer/main.go", "package main\n")
        self.put("viewer/web/map.js")
        self.put("viewer/map.test.mjs")
        self.put("viewer/lib/go.mod", "module example.invalid/lib\n")
        self.put("viewer/lib/a.go", "package lib\n")
        with patch("lab.cli.shutil.which", return_value="available"):
            checks = self.invoke("verify", "--plan")["checks"]
        commands = [c["command"] for c in checks if c["component"] == "viewer"]
        self.assertIn(["gofmt", "-l", "./main.go"], commands)
        self.assertIn(["go", "vet", "-mod=readonly", "./..."], commands)
        self.assertIn(["go", "test", "-mod=readonly", "./..."], commands)
        self.assertIn(
            ["go", "build", "-mod=readonly", "-o", os.devnull, "./..."], commands
        )
        self.assertIn(["node", "--check", "./web/map.js"], commands)
        self.assertIn(["node", "--check", "./map.test.mjs"], commands)
        self.assertIn(["node", "--test", "./map.test.mjs"], commands)
        self.assertIn(["gofmt", "-l", "./a.go"], [c["command"] for c in checks])

    def test_go_checks_cannot_mask_missing_embedded_javascript_tests(self):
        self.put("go.mod", "module example.invalid/viewer\n")
        self.put("main.go", "package main\n")
        self.put("web/map.js")
        with patch("lab.cli.shutil.which", return_value="available"):
            checks = self.invoke("verify", "--plan", code=2)["checks"]
        [failure] = [c for c in checks if c["status"] == "blocked"]
        self.assertIn("Embedded JavaScript requires", failure["reason"])

    def test_go_format_check_fails_on_output_even_with_zero_exit(self):
        self.put("go.mod", "module example.invalid/demo\n")
        source = self.put("main.go", "package   main\n")
        runner = Mock()
        runner.run.return_value = subprocess.CompletedProcess(
            [], 0, stdout=b"main.go\n"
        )
        with (
            patch("lab.cli.shutil.which", return_value="available"),
            patch.object(cli, "subprocess", runner),
        ):
            checks = self.invoke("verify", code=1)["checks"]
            self.assertEqual(checks[0]["status"], "failed")
            self.assertTrue(all(c["status"] == "passed" for c in checks[1:]))
            runner.run.return_value.stdout = b""
            self.assertEqual(self.invoke("verify")["status"], "passed")
            self.assertEqual(source.read_text(), "package   main\n")
            self.assertEqual(
                self.invoke("format", "--plan")["checks"][0]["command"],
                ["gofmt", "-w", "./main.go"],
            )

    def test_format_is_opt_in_and_exemption_expires(self):
        f = self.put("main.py", "x  = 1\n")
        self.put(
            ".lab-format-baseline.json",
            json.dumps({"main.py": hashlib.sha256(f.read_bytes()).hexdigest()}),
        )
        self.assertEqual(self.invoke("verify")["format_baseline"], 1)
        f.write_text("x  = 2\n")
        self.assertEqual(self.invoke("verify", code=1)["status"], "failed")
        self.assertEqual(f.read_text(), "x  = 2\n")
        self.invoke("format")
        self.assertEqual(f.read_text(), "x = 2\n")
        self.invoke("verify")

    def test_python_suite_cannot_silently_run_zero_tests(self):
        f = self.put("tests/test_module.py", "def test_pytest(): pass\n")
        self.assertEqual(self.invoke("test", code=1)["status"], "failed")
        f.write_text(
            "import unittest\nclass Example(unittest.TestCase):\n    def test_ok(self): pass\n"
        )
        self.assertEqual(self.invoke("test")["status"], "passed")

    def test_nested_builds_and_missing_install(self):
        self.app()
        Path("web/node_modules").rmdir()
        self.put("service/sub/pom.xml")
        result = self.invoke("verify", "--plan", code=2)
        self.assertIn("maven", {c["profile"] for c in result["checks"]})
        self.assertTrue(
            any("Install npm" in c.get("reason", "") for c in result["checks"])
        )

    def test_lint_cannot_mask_unsupported_components_or_nested_tests(self):
        self.put("api/Dockerfile", "FROM scratch")
        self.put("api/src/run.mjs")
        self.put("api/src/index.js")
        self.put("api/tests/test_web.py")
        checks = self.invoke("verify", "--plan", code=2)["checks"]
        self.assertEqual(len([c for c in checks if c["profile"] == "unsupported"]), 2)
        self.assertTrue(
            any(c["component"] == "api" and c["stage"] == "test" for c in checks)
        )
