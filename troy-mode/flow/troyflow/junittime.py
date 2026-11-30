"""The last full test run's time, from reports/junit.xml (R26, F07 design 6.1, tstack #147).

A role's command moves to the background after two minutes, and the role then
reports without its result. So above LIMIT seconds a role runs only its PR's
tests, and the main session runs the full suite. JUnit's time runs a little
shorter than the command (161.9 s against 166.8 s in recipe-menu), hence the
margin below two minutes. A role's own reports/junit-pr.xml never counts.
"""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

REPORT = "reports/junit.xml"
LIMIT = 100


def _suites(root: ET.Element) -> list[ET.Element]:
    """The top-level testsuites: CTest's root, or the children of pytest's <testsuites>."""
    if root.tag == "testsuite":
        return [root]
    if root.tag == "testsuites":
        return root.findall("testsuite")
    return []


def _seconds(root: ET.Element) -> float | None:
    """The sum of the top-level testsuites' times, or None when one is missing or not a number."""
    times = [suite.get("time") for suite in _suites(root)]
    if not times or None in times:
        return None
    try:
        values = [float(time) for time in times]
    except ValueError:
        return None
    total = sum(values)
    return total if math.isfinite(total) and min(values) >= 0 else None


def full_run_seconds(folder: Path | str, notes: list[str], label: str = REPORT) -> float | None:
    """Reads how long the last full test run took in a checkout.

    Args:
        folder: The checkout whose reports/junit.xml counts: the brief's own,
            or the main checkout for a team's worktree (F20).
        notes: The brief's notes. A missing or unreadable report adds one,
            and so does a run above LIMIT.
        label: How the notes name the report, without a local path, so that
            two checkouts of one state give the same notes.

    Returns:
        The seconds, or None when the report is missing or holds no time.
    """
    try:
        # The XML comes from the project's own test run, as for troy-check code.
        seconds = _seconds(ET.parse(Path(folder) / REPORT).getroot())  # noqa: S314
    except FileNotFoundError:
        notes.append(f"No full test run's time is known, since {label} is missing: the checks "
                     "name the full suite (R26).")
        return None
    except (OSError, ET.ParseError):
        seconds = None
    if seconds is None:
        notes.append(f"No full test run's time is known, since {label} holds no readable time: "
                     "the checks name the full suite (R26).")
    elif seconds > LIMIT:
        notes.append(f"The last full test run took {seconds:.1f} seconds by {label}, more than "
                     f"{LIMIT}: the role's checks run only the PR's tests, and main_checks holds "
                     "the full suite for the local checks (R26).")
    return seconds
