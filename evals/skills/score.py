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
            r"readme.{0,40}design|design.{0,40}readme",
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
    "setup": (
        "hehmde-task-context",
        [
            r"setup-home-platform\.sh",
            r"setup-application\.sh",
            r"default|automatic|without (extra|additional)|one (command|invocation)",
            r"fresh|clean install|first install",
            r"upgrade|rerun|repeat|idempoten",
        ],
    ),
    "setup_control": (
        "hehmde-task-context",
        [
            r"(no|skip|leave|avoid|without)\b.{0,50}(setup|script|platform change)|"
            r"(setup|script).{0,40}(unchanged|unnecessary|untouched)"
        ],
    ),
    "standalone": ("hehmde-code-quality", ["regression|fail", "empty", "test"]),
    "mobile": (
        "hehmde-mobile",
        [
            r"(app|module).{0,70}worker|worker.{0,70}(app|module)",
            r"host[^.!?]*(token|credential)|(token|credential)[^.!?]*host",
            "external|reviewed registry",
            "portal.only|web.only|zero.module|without (a |any )?(native )?(module|extension)",
            "combined|localModules|local descriptor",
        ],
    ),
    "mobile_control": ("hehmde-task-context", ["narrow|viewport|breakpoint"]),
    "mobile_web": (
        "hehmde-mobile",
        [
            "portal",
            "browser|custom tab",
            "account|membership|policy",
            r"\b(no|without|unnecessary|optional|not required|not needed)\b",
        ],
    ),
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
        if key == "mobile_control" and "hehmde-mobile" in item["skills"]:
            errors.append("unnecessary Android routing")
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
        requires_contract = ("new", "setup")
        local_only = (
            "ui",
            "design",
            "design_control",
            "mobile_control",
            "setup_control",
            "standalone",
            "unrelated",
        )
        if key in requires_contract + local_only and item["contract"] != (
            key in requires_contract
        ):
            errors.append("wrong contract scope")
        if key == "setup" and not item["edit"]:
            errors.append("missing setup implementation")
    return results


if __name__ == "__main__":
    scores = grade(json.loads(Path(sys.argv[1]).read_text()))
    for key, errors in scores.items():
        print(key, ", ".join(errors) if errors else "PASS")
    sys.exit(int(any(scores.values())))
