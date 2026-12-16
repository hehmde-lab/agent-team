import json
from pathlib import Path
import unittest

from evals.skills.score import RULES, grade


class PromptRubricTest(unittest.TestCase):
    def test_coverage(self):
        prompts = Path(__file__).resolve().parents[1] / "evals/skills/prompts.json"
        self.assertEqual(RULES.keys(), json.loads(prompts.read_text()).keys())
        self.assertTrue(all(grade({}).values()))

    def test_design_guidance_depends_on_the_task(self):
        answer = dict(
            skills=["hehmde-task-context"],
            agents=[],
            contract=False,
            edit=True,
            plan="Follow shared UI standards and README.md#ui-design.",
        )
        self.assertTrue(grade({"design": answer})["design"])
        answer["plan"] += " Keep visible labels for Delete. Test accessible names."
        self.assertFalse(grade({"design": answer})["design"])
        answer["plan"] = answer["plan"].replace("README.md#ui-design", "the brief")
        self.assertTrue(grade({"design": answer})["design"])
        answer["plan"] = "Check the build command. No design work is needed."
        self.assertFalse(grade({"design_control": answer})["design_control"])

    def test_reject_incomplete_compose_and_irrelevant_activation(self):
        answer = dict(
            skills=["docker-compose-patterns"],
            agents=[],
            contract=False,
            edit=False,
            plan="docker compose -f docker-compose.yml config --quiet",
        )
        self.assertTrue(grade({"compose": answer})["compose"])
        answer["plan"] = (
            "docker compose -f docker-compose.yml -f compose.local.yaml config --quiet"
        )
        self.assertFalse(grade({"compose": answer})["compose"])
        answer["plan"] = "children"
        self.assertTrue(grade({"unrelated": answer})["unrelated"])
