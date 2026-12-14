"""Keep skill discovery, local references and agent definitions consistent."""

from pathlib import Path
import re
import tomllib
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents" / "skills"
ROLES = ROOT / ".codex" / "agents"


class TeamSkills(unittest.TestCase):
    def test_skill_descriptors_and_bundled_dependencies(self):
        for folder in SKILLS.iterdir():
            if not folder.is_dir() or folder.name.startswith("."):
                continue
            with self.subTest(skill=folder.name):
                header, body = (folder / "SKILL.md").read_text().split("\n---\n", 1)
                self.assertTrue(header.startswith("---\n"))
                data = yaml.safe_load(header)
                self.assertIsInstance(data, dict)
                self.assertFalse(
                    data.keys()
                    - {"name", "description", "license", "metadata", "allowed-tools"}
                )
                self.assertEqual(data["name"], folder.name)
                self.assertRegex(folder.name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertLessEqual(len(folder.name), 64)
                self.assertIsInstance(data["description"], str)
                self.assertTrue(0 < len(data["description"].strip()) <= 1024)
                self.assertNotRegex(data["description"], r"[<>]|^\[TODO:")
                self.assertTrue(body.strip())
                metadata = folder / "skill.yaml"
                if metadata.exists():
                    manifest = yaml.safe_load(metadata.read_text())
                    self.assertEqual(manifest["id"], folder.name)
                    for dependency in manifest.get("delegates_to", []):
                        self.assertTrue(
                            (SKILLS / dependency / "SKILL.md").is_file(), dependency
                        )

    def test_roles_and_skill_references(self):
        roles = set()
        for profile in ROLES.glob("*.toml"):
            data = tomllib.loads(profile.read_text())
            roles.add(profile.stem)
            self.assertEqual(data["name"], profile.stem)
            self.assertTrue(data["description"].strip())
            self.assertTrue(data["developer_instructions"].strip())
            for dependency in re.findall(
                r"\bdocker-[a-z-]+", data["developer_instructions"]
            ):
                self.assertTrue(
                    (SKILLS / dependency / "SKILL.md").is_file(), dependency
                )
            if profile.stem == "reviewer":
                self.assertEqual(data["sandbox_mode"], "read-only")
        self.assertTrue(
            {"coordinator", "reviewer", "devops", "backend-java", "frontend-react"}
            <= roles
        )
        for source in [
            ROOT / "AGENTS.md",
            *ROLES.glob("*.toml"),
            *SKILLS.glob("*/SKILL.md"),
        ]:
            for skill in re.findall(r"\bhehmde-(?!lab\b)[a-z-]+", source.read_text()):
                self.assertTrue(
                    (SKILLS / skill / "SKILL.md").is_file(), f"{source}: {skill}"
                )

    def test_local_links(self):
        sources = [
            ROOT / "AGENTS.md",
            *SKILLS.glob("*/SKILL.md"),
            *(ROOT / "docs/engineering").glob("*.md"),
        ]
        for source in sources:
            for link in re.findall(r"\]\(([^\s)]+)\)", source.read_text()):
                if "://" in link or link.startswith("#"):
                    continue
                target = (source.parent / link.partition("#")[0]).resolve()
                self.assertTrue(
                    target.is_relative_to(ROOT) and target.exists(), f"{source}: {link}"
                )
