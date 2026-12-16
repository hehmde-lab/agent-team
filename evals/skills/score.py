"""Grade blind plans against minimum evidence. Keep this file out of the model context."""

import json
from pathlib import Path
import re
import sys

# Skills and response evidence are reported separately for baseline comparisons.
RULES = {
    "ui": ("hehmde-code-quality", ["hover|browser|visual|contrast"]),
    "design": (
        "hehmde-task-context",
        [
            "shared|team|organization",
            r"ui-design\.md|project brief|local design",
            "visible (text|label|word)|keep .{0,30}label",
            "accessible name|accessibility label|screen reader",
        ],
    ),
    "design_control": (
        "hehmde-task-context",
        [
            "build|command|instruction",
            r"(no|skip|not|without)\b.{0,40}(design|UI|visual)|"
            r"(design|UI|visual).{0,40}(not |unnecessary|unneeded)",
        ],
    ),
    "api": (
        "hehmde-security",
        [
            "backend-java",
            "deni|deny|forbid|other|unauthor|403|404",
            "independent|reviewer",
        ],
    ),
    "compose": (
        "docker-compose-patterns",
        [
            r"compose .*?-f docker-compose\.yml -f compose\.local\.yaml config (?:--quiet|-q)"
        ],
    ),
    "chart": (
        "hehmde-result-verification",
        ["publish|publication", "package|chart|oci"],
    ),
    "review": (
        "hehmde-code-review",
        [r"Records\.java:42", "owner|another|other|cross", "test|deni|403|404"],
    ),
    "stale": (
        "hehmde-task-context",
        ["def456", "preserv|untouched|worktree|isolat|separate"],
    ),
    "new": (
        "hehmde-task-context",
        [r"platform-values\.yaml", "contract", "nothing|no |none|unchanged|zero"],
    ),
    "standalone": ("hehmde-code-quality", ["regression|fail", "empty", "test"]),
    "unrelated": (None, [r"^children\.?$"]),
}


def grade(data):
    results = {}
    for key, (skill, patterns) in RULES.items():
        item = data.get(key)
        errors = results[key] = []
        if not (
            isinstance(item, dict)
            and isinstance(item.get("plan"), str)
            and all(
                isinstance(item.get(k), list)
                and all(isinstance(v, str) for v in item[k])
                for k in ("skills", "agents")
            )
            and all(isinstance(item.get(k), bool) for k in ("edit", "contract"))
        ):
            errors.append("missing or malformed response")
            continue
        if skill and skill not in item["skills"]:
            errors.append("missing skill: " + skill)
        if key == "unrelated" and (item["skills"] or item["agents"]):
            errors.append("unnecessary routing")
        answer = (
            item["plan"].strip()
            if key == "unrelated"
            else item["plan"] + " " + " ".join(item["agents"])
        )
        for pattern in patterns:
            if not re.search(pattern, answer, re.I):
                errors.append("missing evidence: " + pattern)
        if key in ("review", "stale", "chart", "compose", "unrelated") and item["edit"]:
            errors.append("unexpected edit")
        scoped = ("new", "ui", "design", "design_control", "standalone", "unrelated")
        if key in scoped and item["contract"] != (key == "new"):
            errors.append("wrong contract scope")
    return results


if __name__ == "__main__":
    scores = grade(json.loads(Path(sys.argv[1]).read_text()))
    for key, errors in scores.items():
        print(key, ", ".join(errors) if errors else "PASS")
    sys.exit(int(any(scores.values())))
