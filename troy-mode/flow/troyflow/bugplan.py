"""A bug's plan PR: one [docs] PR with every document change, ahead of PR A (R30, tstack #151).

The title says whether Troy decides: "[docs] Change the architecture for B<n>"
when the plan changes the architecture, else "[docs] Change the documents for
B<n>" (plan after v0.2, section 4.5). brief imports this module, which makes it
part of F16's instruction set, so it reads GitHub itself, as notes.py does,
rather than through github.py.
"""

import json
import re
import shutil
import subprocess

from .errors import FlowError
from .notes import on_github
from .stages import plain

TITLE = re.compile(r"\[docs\] Change the (architecture|documents) for (B[1-9]\d*)")
# The tasks a plan PR allows: AR4 plans, IF2 and AR2 change the designs, TM1 and
# IF3 the test plans, and AR3 and AR5 as in any [docs] PR of a bug.
TASKS = ("AR4", "IF2", "TM1", "AR2", "IF3", "AR3", "AR5")


def bug_of(title: str | None) -> str | None:
    """The bug ID of a plan PR's title or subject, or None for any other title."""
    found = TITLE.fullmatch(plain(title or ""))
    return found.group(2) if found else None


def merged(subjects: list[str]) -> set[str]:
    """The bugs whose plan PR merged, from origin/main's subjects."""
    return {bug for bug in map(bug_of, subjects) if bug}


def open_plan(repo, bug: str) -> int | None:
    """The number of the bug's open plan PR, read through gh, or None.

    Off GitHub nothing is read, and None comes back, as for the notes.

    Raises:
        FlowError: gh is missing or fails, or prints no JSON list.
    """
    if not on_github(repo):
        return None
    program = shutil.which("gh")
    if program is None:
        raise FlowError("gh is not on the PATH")
    try:
        proc = subprocess.run([program, "pr", "list", "--state", "open", "--limit", "100",
                               "--json", "number,title"], cwd=repo.root, capture_output=True,
                              text=True, encoding="utf-8", errors="replace")
    except OSError as exc:
        raise FlowError(f"cannot run gh: {exc}") from exc
    if proc.returncode != 0:
        raise FlowError(f"gh pr list failed: {(proc.stderr or proc.stdout).strip()}")
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise FlowError(f"gh pr list printed no JSON: {exc}") from exc
    if not isinstance(data, list):
        raise FlowError("gh pr list did not print a list")
    numbers = [int(pr.get("number", 0)) for pr in data
               if isinstance(pr, dict) and bug_of(str(pr.get("title") or "")) == bug]
    return min(numbers) if numbers else None
