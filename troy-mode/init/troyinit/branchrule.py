"""R21's branch rule: which rulesets the skill should add on main (F06 design 4.7).

The engine calls no one. The skill saves GitHub's answers to files and passes them in:
the rules in force on main (`gh api repos/<o>/<r>/rules/branches/main`) and the
repository's rulesets (`gh api repos/<o>/<r>/rulesets`).
"""

import json
from dataclasses import dataclass
from pathlib import Path

from .errors import InitError

R21_NAME = "R21: main only through PRs"
CHECKS_NAME = "troy-mode checks must pass"
CHECK_CONTEXT = "troy-mode checks"
R21_TYPES = ("deletion", "non_fast_forward", "pull_request")
BODIES = "troy-mode/init/rulesets"


@dataclass(frozen=True)
class Ruleset:
    """One ruleset troy-init adds: its name and its body file in the plugin."""

    name: str
    body: str


RULESETS = (Ruleset(R21_NAME, "r21.json"), Ruleset(CHECKS_NAME, "checks.json"))


def read_list(path: Path | None, option: str) -> list:
    """Reads a file that holds a JSON list, or an empty list when no file is given.

    Raises:
        InitError: The file is missing, is not JSON, or is not a list.
    """
    if path is None:
        return []
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InitError(f"{option} {path}: cannot read GitHub's answer: {exc}") from exc
    if not isinstance(data, list):
        raise InitError(f"{option} {path}: GitHub's answer is not a list: {str(data)[:200]}")
    return data


def _types(rules: list) -> set:
    """The types of the rules in force."""
    return {item.get("type") for item in rules if isinstance(item, dict)}


def _check_required(rules: list) -> bool:
    """Tells whether a required_status_checks rule in force lists troy-mode's check."""
    for item in rules:
        if not isinstance(item, dict) or item.get("type") != "required_status_checks":
            continue
        checks = (item.get("parameters") or {}).get("required_status_checks") or []
        if any(isinstance(c, dict) and c.get("context") == CHECK_CONTEXT for c in checks):
            return True
    return False


def plan_branch_rule(rules: list, rulesets: list, plugin_root: Path) -> dict:
    """Says which of troy-init's rulesets are on, which to add, and which a name holds.

    Args:
        rules: GitHub's list of the rules in force on main.
        rulesets: GitHub's list of the repository's rulesets.
        plugin_root: The tstack folder that holds the bodies.

    Returns:
        The report: r21, checks, existing, add, and held (F06 design 4.7).
    """
    on = {R21_NAME: set(R21_TYPES) <= _types(rules), CHECKS_NAME: _check_required(rules)}
    existing = [{"id": item.get("id"), "name": item.get("name"),
                 "enforcement": item.get("enforcement")}
                for item in rulesets if isinstance(item, dict)]
    add, held = [], []
    for ruleset in RULESETS:
        if on[ruleset.name]:
            continue
        same = next((item for item in existing if item["name"] == ruleset.name), None)
        if same is not None:
            held.append({"name": ruleset.name, "id": same["id"],
                         "enforcement": same["enforcement"]})
        else:
            body = (Path(plugin_root).resolve() / BODIES / ruleset.body).as_posix()
            add.append({"name": ruleset.name, "body": body})
    return {"command": "branch-rule", "r21": on[R21_NAME], "checks": on[CHECKS_NAME],
            "existing": existing, "add": add, "held": held}


def to_text(report: dict) -> str:
    """The report for a person."""
    lines = [f"R21's ruleset ({R21_NAME}): {'on' if report['r21'] else 'not on'}",
             f"The check's ruleset ({CHECKS_NAME}): {'on' if report['checks'] else 'not on'}"]
    for item in report["existing"]:
        lines.append(f"Existing ruleset {item['id']}: {item['name']} ({item['enforcement']}), "
                     "stays as it is")
    for item in report["add"]:
        lines.append(f"Add: {item['name']}, body {item['body']}")
    for item in report["held"]:
        lines.append(f"Held: {item['name']} is the name of ruleset {item['id']} "
                     f"({item['enforcement']}); ask Troy")
    if not report["add"] and not report["held"]:
        lines.append("Nothing to add.")
    return "\n".join(lines) + "\n"


def to_json(report: dict) -> str:
    """The report as JSON."""
    return json.dumps(report, indent=2) + "\n"
