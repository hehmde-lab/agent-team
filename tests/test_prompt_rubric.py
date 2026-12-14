import json
from pathlib import Path
import unittest

from evals.skills.score import RULES, grade


class PromptRubricTest(unittest.TestCase):
    def test_coverage(self):
        prompts = Path(__file__).resolve().parents[1] / "evals/skills/prompts.json"
        self.assertEqual(RULES.keys(), json.loads(prompts.read_text()).keys())
        self.assertTrue(all(grade({}).values()))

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
