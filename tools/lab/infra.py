"""Offline checks for deployment inputs. Never run the project scripts or a rollout."""

import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import yaml

from .model import Check, baseline

ROOT = Path(".")
DECLARATION = Path("platform-values.yaml")
COMPOSE_NAMES = (
    "compose.yaml",
    "compose.yml",
    "docker-compose.yaml",
    "docker-compose.yml",
)
RUN = (sys.executable, "-P", "-m", "lab.infra")


def _compose_command() -> list[str]:
    """Prefer the pinned standalone Compose v2 client over a system plugin."""
    if not shutil.which("docker-compose") and shutil.which("docker"):
        config = Path(os.getenv("DOCKER_CONFIG") or Path.home() / ".docker")
        for folder in (
            config,
            Path("/usr/libexec/docker"),
            Path("/usr/lib/docker"),
            Path("/usr/local/lib/docker"),
            Path("/usr/local/libexec/docker"),
        ):
            if os.access(folder / "cli-plugins/docker-compose", os.X_OK):
                return ["docker", "compose"]
    return ["docker-compose"]


def _compose(root: Path, folder: Path) -> Check:
    """Use explicit file order, including a local override if supplied."""
    directory = root / folder
    explicit = os.getenv("COMPOSE_FILE") if folder == ROOT else None
    if explicit:
        names = explicit.split(os.getenv("COMPOSE_PATH_SEPARATOR") or os.pathsep)
    else:
        names = [name for name in COMPOSE_NAMES if (directory / name).is_file()]
        if len(names) != 1:
            return Check(
                folder,
                "compose",
                "lint",
                (),
                reason="Select the intended base file with COMPOSE_FILE",
            )
        for kind in ("override", "local"):
            candidates = [name.replace(".", f".{kind}.", 1) for name in COMPOSE_NAMES]
            names.extend(name for name in candidates if (directory / name).is_file())
    cmd = _compose_command()
    if (directory / ".env.example").is_file():
        cmd.extend(("--env-file", ".env.example"))
    for name in names:
        path = (directory / name).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            return Check(
                folder, "compose", "lint", (), reason="Missing or external Compose file"
            )
        cmd.extend(("-f", name))
    return Check(folder, "compose", "lint", (*cmd, "config", "--quiet"))


def _build_files(root: Path, values: dict) -> set[Path]:
    """Match the provider's release matrix, including a separate Dockerfile path."""
    components = values.get("components") if isinstance(values, dict) else None
    if not isinstance(components, dict) or not components:
        raise ValueError("Expected a nonempty components map")
    dockerfiles = set()
    for name, spec in components.items():
        if (
            not isinstance(name, str)
            or not re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", name)
            or name == "release"
        ):
            raise ValueError("Invalid or reserved component name")
        config = spec.get("build", {}) if isinstance(spec, dict) else None
        if not isinstance(config, dict) or config.keys() - {
            "enabled",
            "context",
            "dockerfile",
        }:
            raise ValueError(f"Invalid build settings for {name}")
        if not isinstance(config.get("enabled", True), bool):
            raise ValueError(f"Expected boolean build.enabled for {name}")
        if config.get("enabled", True) is False:
            continue
        for key, default in (("context", name), ("dockerfile", f"{name}/Dockerfile")):
            raw = config.get(key, default)
            if not isinstance(raw, str) or not raw or Path(raw).is_absolute():
                raise ValueError(f"Expected a repository-relative {key} for {name}")
            path = (root / raw).resolve()
            if not path.is_relative_to(root) or not (
                path.is_file() if key == "dockerfile" else path.is_dir()
            ):
                raise ValueError(f"Missing or external {key} for {name}")
            if key == "dockerfile":
                dockerfiles.add(path.relative_to(root))
    return dockerfiles


def _platform(root: Path, dockerfiles: set[Path]) -> Check:
    try:
        values = yaml.safe_load((root / DECLARATION).read_text(encoding="utf-8"))
        dockerfiles.update(_build_files(root, values))
    except yaml.YAMLError:
        return Check(
            ROOT, "platform", "test", (), reason="Invalid YAML in platform-values.yaml"
        )
    except (ValueError, OSError) as error:
        return Check(ROOT, "platform", "test", (), reason=str(error))
    provider = Path(
        os.getenv("LAB_PLATFORM_ROOT") or root.parent / "home-platform"
    ).resolve()
    chart = provider / "helm/application"
    if not (chart / "Chart.yaml").is_file():
        return Check(
            ROOT,
            "platform",
            "test",
            (),
            reason="Set LAB_PLATFORM_ROOT to the provider checkout",
        )
    if not shutil.which("helm"):
        return Check(
            ROOT,
            "platform",
            "test",
            (),
            reason="helm is required for offline contract checks",
        )
    return Check(ROOT, "platform", "test", (*RUN, "contract", str(chart)))


def discover(root: Path, files: set[Path]) -> list[Check]:
    """Identify infrastructure inputs, excluding the vendored skill samples."""
    files = {
        p
        for p in files
        if not (p.parts[:2] == (".agents", "skills") and "assets" in p.parts)
    }
    checks = []
    scripts = {p for p in files if p.suffix in {".sh", ".bash"}}
    if scripts:
        checks.append(
            Check(
                ROOT,
                "shell",
                "lint",
                ("shellcheck", "-S", "warning", *sorted(f"./{p}" for p in scripts)),
            )
        )
        for stage, flag, paths in (
            ("format:check", "-d", scripts - baseline(root)),
            ("format", "-w", scripts),
        ):
            targets = sorted(f"./{p}" for p in paths)
            if targets:
                checks.append(
                    Check(ROOT, "shell", stage, ("shfmt", "-i", "2", flag, *targets))
                )
    workflows = sorted(
        str(p)
        for p in files
        if p.parent == Path(".github/workflows") and p.suffix in {".yml", ".yaml"}
    )
    if workflows:
        checks.append(Check(ROOT, "workflows", "lint", ("actionlint", *workflows)))

    dockerfiles = {
        p
        for p in files
        if p.name == "Dockerfile"
        or p.name.startswith("Dockerfile.")
        or p.name.endswith(".Dockerfile")
    }
    if DECLARATION in files:
        checks.append(_platform(root, dockerfiles))
    for path in sorted(dockerfiles):
        checks.append(
            Check(
                path.parent,
                "docker",
                "lint",
                ("hadolint", "--failure-threshold", "error", f"./{path.name}"),
            )
        )
    folders = {p.parent for p in files if p.name in COMPOSE_NAMES}
    if os.getenv("COMPOSE_FILE"):
        folders.add(ROOT)
    for folder in sorted(folders):
        checks.append(_compose(root, folder))

    for chart in sorted(p.parent for p in files if p.name == "Chart.yaml"):
        checks.append(Check(chart, "helm", "lint", ("helm", "lint", ".")))
        # Keep generated Secrets and interpolated Helm errors out of log output.
        if shutil.which("helm"):
            checks.append(Check(chart, "helm", "build", (*RUN, "render", ".")))
        else:
            checks.append(
                Check(chart, "helm", "build", (), reason="Missing executable: helm")
            )
    return checks


def _helm(*args: str, reject: tuple[str, ...] = ()) -> str:
    """Never include rendered resources, values or interpolated errors in logs."""
    result = subprocess.run(["helm", *args], text=True, capture_output=True)
    if reject:
        if result.returncode == 0 or not any(text in result.stderr for text in reject):
            raise ValueError("Expected offline Helm rejection for " + ", ".join(reject))
    elif result.returncode:
        raise ValueError("Helm failed. Inspect the chart and declaration locally.")
    return result.stdout


def _icon_override(chart: str, gateway: dict) -> dict | None:
    path = gateway.get("icon")
    if gateway.get("iconPng") is not None:
        if path is not None:
            raise ValueError("Choose gateway.icon or gateway.iconPng")
        return None
    implicit = path is None
    if implicit:
        defaults = Path(chart) / "values.yaml"
        if not defaults.is_file():
            return None
        path = (
            yaml.safe_load(defaults.read_text(encoding="utf-8"))
            .get("gateway", {})
            .get("icon")
        )
        if path is None:
            return None
    if path == "":
        return {"icon": None, "iconPng": ""}
    if (
        not isinstance(path, str)
        or len(path) > 255
        or not re.fullmatch(
            r"(?:\./)?(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.png",
            path,
        )
    ):
        raise ValueError("gateway.icon must be a project-relative PNG path")
    source = DECLARATION.parent
    for part in Path(path).parts:
        source /= part
        if source.is_symlink():
            raise ValueError("gateway.icon cannot use symbolic links")
    if implicit and not source.exists():
        return None
    if not source.is_file() or not source.resolve().is_relative_to(
        DECLARATION.parent.resolve()
    ):
        raise ValueError("Missing or invalid gateway.icon file")
    if not 0 < source.stat().st_size <= 32768:
        raise ValueError("gateway.icon must be nonempty and at most 32 KiB")
    return {
        "icon": None,
        "iconPng": base64.b64encode(source.read_bytes()).decode("ascii"),
    }


def contract(chart: str) -> None:
    values = yaml.safe_load(DECLARATION.read_text(encoding="utf-8"))
    icon = _icon_override(chart, values.get("gateway", {}))
    with TemporaryDirectory() as temp:
        flags = ("-f", str(DECLARATION))
        if icon is not None:
            # Let the provider validate the PNG. Keep the bytes off the command line.
            override = Path(temp) / "icon.json"
            override.write_text(json.dumps({"gateway": icon}), encoding="utf-8")
            flags += ("-f", str(override))
        _check_render(chart, values, flags)


def _check_render(chart: str, values: dict, inputs: tuple[str, ...]) -> None:
    name = values.get("nameOverride") or "example"
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        raise ValueError("Invalid release name")
    flags = ("--namespace", name, *inputs)
    gateway = values.get("gateway", {})
    routes = gateway.get("routes", [])
    if not isinstance(routes, list):
        raise ValueError("gateway.routes must be a list")
    offline = ()
    needs_origin = bool(routes)
    for component, spec in values.get("components", {}).items():
        uses = spec.get("config", {}).get("uses", [])
        if not isinstance(uses, list):
            raise ValueError("config.uses must be a list")
        needs_origin |= "gateway" in uses
        if "bootstrap" in uses:
            remaining = [service for service in uses if service != "bootstrap"]
            offline += (
                "--set-json",
                f"components.{component}.config.uses={json.dumps(remaining)}",
            )
    if needs_origin and not gateway.get("origin"):
        # Managed setup supplies the portal host. Never query a live cluster here.
        flags += ("--set-string", "gateway.origin=https://portal.example.ts.net")
    register = gateway.get("registration", {}).get("enabled", False)
    active = gateway.get("routesEnabled", False)
    reconcile = gateway.get("automaticReconciliation", False)
    if active and not gateway.get("policyConfigured"):
        raise ValueError("Gateway activation requires a verified policy acknowledgment")
    if (active or reconcile) and not register:
        raise ValueError(
            "Gateway routes and automatic reconciliation require registration"
        )
    if offline or values.get("platformBootstrap", {}).get("enabled") or register:
        _helm(
            "template",
            name,
            chart,
            *flags,
            reject=(
                "platform bootstrap admission protection is unavailable",
                "application registration requires an installed platform registration guard",
                "gateway routes require installed platform registration guard",
                "gateway requires installed guard",
            ),
        )
        print(
            "Verified offline guard rejection. Live lookups and gateway activation excluded from workload render."
        )
        flags += offline + (
            "--set",
            "platformBootstrap.enabled=false,gateway.registration.enabled=false,"
            "gateway.routesEnabled=false,gateway.automaticReconciliation=false,"
            "gateway.mobile.enabled=false",
        )
    _helm("lint", chart, *flags)
    rendered = _helm("template", name, chart, *flags)
    if routes:
        # A provider ignoring basePath could expose the wrong public URL.
        _helm(
            "template",
            name,
            chart,
            *flags,
            "--set-string",
            "gateway.basePath=../invalid",
            reject=("gateway.basePath",),
        )
    resources = {
        (r["kind"], r["metadata"]["name"], r["metadata"].get("namespace")): r
        for r in yaml.safe_load_all(rendered)
        if r
    }
    for component, settings in values["components"].items():
        target = f"{name}-{component}"
        scheduled = "cronJob" in settings
        expected = ("CronJob",) if scheduled else ("Deployment", "Service")
        for kind in expected:
            if (kind, target, name) not in resources:
                raise ValueError(
                    f"Missing {kind} for {component} in the application namespace"
                )
        for kind in {"Deployment", "Service", "CronJob"} - set(expected):
            if (kind, target, name) in resources:
                raise ValueError(f"Unexpected {kind} for {component}")
        if scheduled:
            cron = settings["cronJob"]
            spec = resources["CronJob", target, name].get("spec", {})
            if not isinstance(cron, dict) or any(
                not cron.get(key) or spec.get(key) != cron[key]
                for key in ("schedule", "timeZone")
            ):
                raise ValueError(f"Incorrect CronJob schedule for {component}")
    _helm(
        "template",
        name,
        chart,
        *flags,
        "--set-string",
        "platformBootstrap.administratorSubject=invalid",
        reject=(
            "platform administrator subject must come from platform configuration",
        ),
    )


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in {"contract", "render"}:
        sys.exit("Expected: python -m lab.infra {contract|render} CHART")
    try:
        if sys.argv[1] == "contract":
            contract(sys.argv[2])
        else:
            _helm("template", "example", sys.argv[2])
    except ValueError as error:
        sys.exit(str(error))
    except (yaml.YAMLError, KeyError, TypeError, AttributeError):
        sys.exit("Invalid application values or rendered Kubernetes resource")
