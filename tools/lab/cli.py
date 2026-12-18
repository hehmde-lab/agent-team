"""Run shared development and pre-delivery checks locally."""

import argparse
from dataclasses import replace
import json
from importlib.metadata import version
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

from .discovery import affected, changed, discover, sources
from .model import Check, baseline

VERSION = version("hehmde-lab")
ORDER = ["format:check", "lint", "test", "build", "format"]


def plan(root, args):
    files = sources(root)
    tasks = discover(root, files)
    scope = "full"
    if args.changed:
        folder = affected(root, files, changed(root, args.base))
        if folder and not any(t.profile == "unsupported" or t.reason for t in tasks):
            scope = f"partial ({folder})"
            tasks = [t for t in tasks if t.component.is_relative_to(folder)]
        else:
            scope = "full (conservative fallback)"
    if args.command == "verify":
        tasks = [t for t in tasks if t.stage != "format"]
    else:
        tasks = [
            t for t in tasks if t.stage == args.command or t.profile == "unsupported"
        ]
    if not tasks:
        tasks = [
            Check(
                Path("."),
                "unknown",
                args.command,
                (),
                reason="No applicable checks found",
            )
        ]
    tasks.sort(key=lambda t: ORDER.index(t.stage) if t.stage in ORDER else 99)
    # Gradle evaluates all selected tasks in one graph, so tests run only once.
    if args.command == "verify":
        for folder in sorted({t.component for t in tasks if t.profile == "gradle"}):
            group = [
                t for t in tasks if t.profile == "gradle" and t.component == folder
            ]
            combined = replace(
                group[0],
                stage="format:check+check+test+build",
                argv=group[0].argv[:-1] + tuple(t.argv[-1] for t in group),
            )
            tasks = [t for t in tasks if t not in group] + [combined]
    return tasks, scope


def windows_command(cwd, cmd):
    # CreateProcess does not resolve .cmd and .bat like a Windows shell.
    if not cmd:
        return cmd
    if cmd[0] == "npm":
        return ("npm.cmd", *cmd[1:])
    for wrapper in ("./gradlew.bat", "./mvnw.cmd"):
        if cmd[0] == wrapper[:-4] and (cwd / wrapper).is_file():
            return ((cwd / wrapper).absolute().as_posix(), *cmd[1:])
    return cmd


def run(root, task, args):
    cwd = root / task.component
    cmd = windows_command(cwd, task.argv) if os.name == "nt" else task.argv
    entry = {
        "component": task.component.as_posix(),
        "profile": task.profile,
        "stage": task.stage,
        "command": list(cmd),
    }
    label = f"[{entry['component']} / {task.profile} / {task.stage}]"
    if not args.json:
        print(label, shlex.join(cmd), flush=True)
    reason = task.reason
    if not reason and (
        not cmd
        or not (
            os.access(cwd / cmd[0], os.X_OK) if "/" in cmd[0] else shutil.which(cmd[0])
        )
    ):
        reason = f"Missing executable: {cmd[0]}" if cmd else "Missing command"
    if reason:
        entry.update(status="blocked", reason=reason)
    elif args.plan:
        entry.update(status="planned")
    else:
        env = {**os.environ, **task.env, "PYTHONDONTWRITEBYTECODE": "1"}
        env["PYTHONPATH"] = os.pathsep.join(
            filter(
                None, [str(Path(__file__).resolve().parents[1]), env.get("PYTHONPATH")]
            )
        )
        try:
            # gofmt -l reports unformatted paths but exits zero on valid syntax.
            check_format = cmd[:2] == ("gofmt", "-l")
            output = sys.stderr if args.json else None
            result = subprocess.run(
                cmd,
                cwd=cwd,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE if check_format else output,
            )
            returncode = result.returncode
            if check_format and result.stdout:
                print(os.fsdecode(result.stdout), end="", file=output)
                returncode = returncode or 1
            entry.update(
                returncode=returncode,
                status="passed" if returncode == 0 else "failed",
            )
        except OSError as exc:
            entry.update(status="blocked", reason=str(exc))
    if not args.json:
        print(" ", entry["status"].upper(), entry.get("reason", ""), flush=True)
    return entry


def tool_versions(root, tasks):
    """Read installed and locked versions without executing build files or wrappers."""
    result = {"python": sys.version.split()[0], "ruff": version("ruff")}
    for path in sorted({t.component for t in tasks}):
        folder = root / path
        wrapper = folder / "gradle/wrapper/gradle-wrapper.properties"
        if wrapper.is_file():
            match = re.search(r"gradle-([0-9.]+)-(bin|all)\.zip", wrapper.read_text())
            if match:
                result[f"{path}/gradle"] = match[1]
        lock = folder / "package-lock.json"
        if lock.is_file():
            packages = json.loads(lock.read_text()).get("packages", {})
            for tool in ("typescript", "eslint", "prettier", "vitest"):
                pkg = packages.get("node_modules/" + tool, {})
                if "version" in pkg:
                    result[f"{path}/{tool}"] = pkg["version"]
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(prog="lab", description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument(
        "command", choices=["verify", "format", "lint", "test", "build"]
    )
    parser.add_argument(
        "--changed",
        action="store_true",
        help="quick check for isolated component changes",
    )
    parser.add_argument("--base", default="origin/main", help="base ref for --changed")
    parser.add_argument(
        "--plan", action="store_true", help="list commands without running them"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit JSON on stdout and tool output on stderr",
    )
    args = parser.parse_args(argv)
    root = Path.cwd()
    versions = {}
    try:
        tasks, scope = plan(root, args)
        versions = tool_versions(root, tasks)
        grandfathered = len(baseline(root)) if args.command == "verify" else 0
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        tasks = [Check(Path("."), "discovery", args.command, (), reason=str(exc))]
        scope = "unknown"
        grandfathered = 0
    inapplicable = []
    if (
        args.command == "verify"
        and scope != "unknown"
        and not any(t.profile in {"unknown", "unsupported"} for t in tasks)
    ):
        inapplicable = [
            stage
            for stage in ORDER[:-1]
            if not any(
                stage in t.stage or (t.profile == "gradle" and stage == "lint")
                for t in tasks
            )
        ]
    if not args.json:
        print(f"lab {VERSION} {args.command} · {scope}", flush=True)
        if args.plan:
            print(
                "Installed Python tools and project pins:",
                ", ".join(f"{k} {v}" for k, v in versions.items()),
            )
        if inapplicable:
            print("Inapplicable stages:", ", ".join(inapplicable))
        if grandfathered:
            print(f"Formatting baseline: {grandfathered} unchanged files", flush=True)
    results = [run(root, t, args) for t in tasks]
    states = {r["status"] for r in results}
    status = (
        "blocked"
        if "blocked" in states
        else "failed"
        if "failed" in states
        else "planned"
        if args.plan
        else "passed"
    )
    if args.json:
        print(
            json.dumps(
                dict(
                    version=VERSION,
                    tools=versions,
                    inapplicable=inapplicable,
                    scope=scope,
                    command=args.command,
                    status=status,
                    format_baseline=grandfathered,
                    checks=results,
                )
            )
        )
    else:
        print(f"{args.command} {scope}: {status.upper()}")
    return {"blocked": 2, "failed": 1}.get(status, 0)
