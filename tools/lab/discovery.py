"""Discover tasks without running project scripts or importing project code."""

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

from . import infra
from .model import Check, baseline

ROOT = Path(".")
IGNORED = {
    ".git",
    ".venv",
    "node_modules",
    "__pycache__",
    "dist",
    "target",
    ".gradle",
    ".ruff_cache",
}
JAVA = {"pom.xml", "build.gradle", "build.gradle.kts"}
UNSUPPORTED = {"Cargo.toml", "Gemfile", "composer.json", "mix.exs"}


def git(root, *args):
    return subprocess.run(
        ["git", *args], cwd=root, capture_output=True, check=True
    ).stdout


def paths(data):
    return {Path(os.fsdecode(x)) for x in data.split(b"\0") if x}


def sources(root):
    try:
        if git(root, "rev-parse", "--show-prefix").strip():
            raise ValueError("Run from the repository root")
        candidates = paths(
            git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        )
    except (OSError, subprocess.CalledProcessError):
        candidates = set()
        for current, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in IGNORED and d != "build"]
            candidates.update(
                (Path(current) / name).relative_to(root) for name in files
            )
    return {
        f
        for f in candidates
        if not IGNORED.intersection(f.parts)
        and (root / f).is_file()
        and (root / f).resolve().is_relative_to(root)
    }


def changed(root, base):
    try:
        commit = git(root, "merge-base", "--", base, "HEAD").decode().strip()
        return paths(
            git(root, "diff", "--name-only", "--no-renames", "-z", commit, "--")
        ) | paths(git(root, "ls-files", "-z", "-o", "--exclude-standard"))
    except (OSError, subprocess.CalledProcessError):
        return None


def affected(root, files, changes):
    """Only narrow a quick run to isolated leaf builds. Shared or unknown changes require a full run."""
    if (
        not changes
        or not changes <= files
        or any(
            len(p.parts) < 3
            or p.parts[1] not in {"src", "test", "tests"}
            or p.suffix not in {".ts", ".tsx", ".js", ".jsx", ".css", ".java", ".kt"}
            for p in changes
        )
    ):
        return None
    tops = {p.parts[0] for p in changes}
    if len(tops) != 1 or any(len(p.parts) == 1 for p in changes):
        return None
    folder = Path(next(iter(tops)))
    manifests = [
        f for f in files if f.name in JAVA | {"package.json", "pyproject.toml"}
    ]
    if not any(f.parent == folder for f in manifests) or any(
        f.parent == ROOT for f in manifests
    ):
        return None
    # Multiple builds of the same stack can share modules, dependencies or workspaces.
    for manifest in manifests:
        if manifest.parent == folder and any(
            f.parent != folder
            and (f.name == manifest.name or (f.name in JAVA and manifest.name in JAVA))
            for f in manifests
        ):
            return None
    return folder


def node(root, folder, files):
    package = json.loads((root / folder / "package.json").read_text(encoding="utf-8"))
    deps = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
    profile = "react" if "react" in deps else "node"
    scripts = package.get("scripts", {})
    for stage in ("format:check", "lint", "test", "build", "format"):
        name = stage
        if (
            not scripts.get(name)
            or not scripts[name].strip()
            or "no test specified" in scripts[name]
        ):
            yield Check(folder, profile, stage, (), reason=f"Missing npm script {name}")
        else:
            missing = deps and not any(
                (root / parent / "node_modules").is_dir()
                for parent in (folder, *folder.parents)
            )
            yield Check(
                folder,
                profile,
                stage,
                ("npm", "run", name),
                reason="Install npm dependencies first" if missing else "",
            )
    if (
        folder / "tsconfig.json" in files
        and "tsc" not in scripts.get("build", "")
        and not (
            scripts.get("typecheck") and "npm run typecheck" in scripts.get("build", "")
        )
    ):
        if scripts.get("typecheck"):
            yield Check(folder, profile, "lint", ("npm", "run", "typecheck"))
        else:
            yield Check(folder, profile, "lint", (), reason="Missing TypeScript check")


def java(folder, filename, files):
    maven = filename == "pom.xml"
    wrapper = "mvnw" if maven else "gradlew"
    tool = (
        f"./{wrapper}" if folder / wrapper in files else ("mvn" if maven else "gradle")
    )
    options = ("-B", "-ntp") if maven else ("--no-daemon",)
    tasks = (
        {
            "format": "spotless:apply",
            "format:check": "spotless:check",
            "lint": "validate",
            "test": "test",
            "build": "package",
        }
        if maven
        else {
            "format": "spotlessApply",
            "format:check": "spotlessCheck",
            "lint": "check",
            "test": "test",
            "build": "build",
        }
    )
    for stage, task in tasks.items():
        yield Check(
            folder, "maven" if maven else "gradle", stage, (tool, *options, task)
        )


def go_checks(folder, files):
    # A nested module owns its own sources. npm projects keep their own checks.
    owned = [
        f.relative_to(folder)
        for f in sorted(files)
        if f.suffix in {".go", ".js", ".mjs"}
        and next((p for p in f.parents if p / "go.mod" in files), None) == folder
        and not (
            f.suffix != ".go" and any(p / "package.json" in files for p in f.parents)
        )
    ]
    go = [f"./{f.as_posix()}" for f in owned if f.suffix == ".go"]
    if not go:
        yield Check(folder, "go", "build", (), reason="No Go source in module")
        return
    yield Check(folder, "go", "format:check", ("gofmt", "-l", *go))
    yield Check(folder, "go", "format", ("gofmt", "-w", *go))
    for stage, command in (("lint", "vet"), ("test", "test"), ("build", "build")):
        output = ("-o", os.devnull) if stage == "build" else ()
        yield Check(
            folder, "go", stage, ("go", command, "-mod=readonly", *output, "./...")
        )
    tests = []
    for path in owned:
        if path.suffix in {".js", ".mjs"}:
            arg = f"./{path.as_posix()}"
            yield Check(folder, "javascript", "lint", ("node", "--check", arg))
            if path.name == "test.mjs" or path.name.endswith(".test.mjs"):
                tests.append(arg)
    if tests:
        yield Check(folder, "javascript", "test", ("node", "--test", *tests))
    elif any(path.suffix in {".js", ".mjs"} for path in owned):
        yield Check(
            folder,
            "unsupported",
            "test",
            (),
            reason="Embedded JavaScript requires test.mjs or *.test.mjs",
        )


def python_checks(root, files):
    py = {f for f in files if f.suffix == ".py"}
    modules = {f.parent for f in files if f.name == "pyproject.toml"}
    if not py and not modules:
        return
    active = py - baseline(root)
    if py:
        # Run defect checks on all files, even files grandfathered for whitespace.
        yield Check(
            ROOT,
            "python",
            "lint",
            (
                "ruff",
                "check",
                "--no-fix",
                "--select",
                "E9,F",
                *(f"./{path}" for path in sorted(py)),
            ),
        )
        if active:
            yield Check(
                ROOT,
                "python",
                "format:check",
                (
                    "ruff",
                    "format",
                    "--check",
                    *(f"./{path}" for path in sorted(active)),
                ),
            )
        yield Check(
            ROOT,
            "python",
            "format",
            ("ruff", "format", *(f"./{path}" for path in sorted(py))),
        )
    suites = {
        parent.parent
        for f in py
        if f.match("test*.py") or f.match("*_test.py")
        for parent in f.parents
        if parent.name == "tests"
    }
    for folder in sorted(modules | suites | {ROOT}):
        tests = folder / "tests"
        project = (
            tomllib.loads((root / folder / "pyproject.toml").read_text())
            if folder in modules
            else {}
        )
        if "pytest" in project.get("tool", {}) or (folder / "pytest.ini") in files:
            yield Check(folder, "python", "test", ("pytest",))
        elif any(f.is_relative_to(tests) and f.match("test*.py") for f in py):
            yield Check(
                folder,
                "python",
                "test",
                (sys.executable, "-m", "lab.suite"),
            )
        elif folder in modules or folder in suites:
            yield Check(
                folder, "python", "test", (), reason="No Python test suite in tests/"
            )
        if folder in modules:
            yield Check(
                folder,
                "python",
                "build",
                (sys.executable, "-m", "build", "--wheel", "--no-isolation"),
            )


def discover(root, files):
    checks = []
    for f in sorted(files):
        if f.name == "package.json":
            checks.extend(node(root, f.parent, files))
        elif f.name == "go.mod":
            checks.extend(go_checks(f.parent, files))
        elif f.name in JAVA:
            # A parent build can omit a nested module or use another tool entirely.
            checks.extend(java(f.parent, f.name, files))
        elif f.name in UNSUPPORTED or f.suffix in {".csproj", ".fsproj"}:
            checks.append(
                Check(
                    f.parent,
                    "unsupported",
                    "build",
                    (),
                    reason=f"No profile for {f.name}",
                )
            )
    # Do not let workflow or Docker lint alone turn an unrecognised source tree green.
    source_types = {
        ".ts": {"package.json"},
        ".tsx": {"package.json"},
        ".jsx": {"package.json"},
        ".js": {"package.json", "go.mod"},
        ".mjs": {"package.json", "go.mod"},
        ".cjs": {"package.json"},
        ".java": JAVA,
        ".kt": JAVA,
        ".go": {"go.mod"},
        ".rs": {"Cargo.toml"},
    }
    missing = {}
    for f in sorted(files):
        if (
            not f.name.startswith("Dockerfile.")
            and f.suffix in source_types
            and not any(
                parent / marker in files
                for parent in f.parents
                for marker in source_types[f.suffix]
            )
        ):
            missing.setdefault((f.parts[0], f.suffix), f)
    for f in missing.values():
        checks.append(
            Check(
                f.parent,
                "unsupported",
                "build",
                (),
                reason=f"No build manifest for {f}",
            )
        )
    checks.extend(python_checks(root, files))
    checks.extend(infra.discover(root, files))
    return checks
