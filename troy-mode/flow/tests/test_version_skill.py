"""The release step ``version`` in the entry skill and in PM4 (R28; the S7 contract 9).

Written from the S7 contract (section 9's skill and PM4 bullets), tstack issue #149, and the
plan after v0.2 (section 4.7) before the change. Text tests of two files:

- ``skills/troy-mode/SKILL.md``, section "## Version release": the table of "### The release
  steps" has a row whose first cell names `` `version` ``, after the Ready row and before the
  `` `version-tests` `` row; the release steps name ``raise-version --tag``, the title
  ``[version] Raise the version to <tag>``, that no role runs and nothing is reviewed in that
  PR, and where raise-version's ``others`` go (prototypes to PM4, tests to TE5 or TE3, source
  to ``[version] files`` through a ``[rules]`` PR); "### Patch releases (D75)" names the step
  ``version`` or ``raise-version``.
- ``troy-mode/roles/product-manager.md``, "### PM4 Version": a step says PM4 updates the
  prototypes that raise-version reported as holding the old version.

Slips caught here (the contract's planted bugs of section 10 are code bugs, caught by
``test_version_step.py`` and ``test_raise_version.py``; these are the text's counterparts):

- "the step after the version tests", in the skill's table: ``ReleaseStepsTests.test_table_has_
  the_version_row_between_ready_and_version_tests``;
- "a patch release without the step", in the skill: ``ReleaseStepsTests.test_patch_releases_
  name_the_step``;
- the step without its command, its title, or "no role, no review": ``ReleaseStepsTests.test_
  names_raise_version_and_the_title`` and ``test_says_no_role_runs_and_nothing_is_reviewed``;
- ``others`` left without their owners: ``ReleaseStepsTests.test_names_where_others_go``;
- PM4 not told to update the prototypes: ``Pm4Tests.test_pm4_updates_the_reported_prototypes``.

On ``origin/main`` (fed3d27) every test fails: neither file names the step, raise-version, or
the ``[version]`` PR.

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_version_skill.py" -v
"""

import re
import unittest

from flow_helpers import PLUGIN_ROOT

SKILL = PLUGIN_ROOT / "skills/troy-mode/SKILL.md"
PRODUCT_MANAGER = PLUGIN_ROOT / "troy-mode/roles/product-manager.md"
TITLE = "[version] Raise the version to <tag>"
# A negation at most three words before "review", as in "nothing is reviewed", "no review",
# "not reviewed", "no one reviews it", or "without a review".
NO_REVIEW = re.compile(r"(?i)\b(?:no|nothing|not|never|without|nobody|none)\b\W+(?:\w+\W+){0,3}?"
                       r"review")


def read(path) -> str:
    """A file's text with LF line endings, or "" when it does not exist."""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n") if path.is_file() else ""


def section(body: str, heading: str) -> str:
    """The text from a heading line up to the next heading of the same level or higher.

    Args:
        body: The document's text.
        heading: The whole heading line, such as ``### The release steps``.

    Returns:
        The section, its heading included, or "" when the heading is missing.
    """
    level = len(heading) - len(heading.lstrip("#"))
    lines = body.split("\n")
    start = next((i for i, line in enumerate(lines) if line.strip() == heading), None)
    if start is None:
        return ""
    fenced = False
    for end in range(start + 1, len(lines)):
        line = lines[end]
        if line.lstrip().startswith("```"):
            fenced = not fenced
        marks = len(line) - len(line.lstrip("#"))
        if not fenced and 0 < marks <= level and line[marks:marks + 1] == " ":
            return "\n".join(lines[start:end])
    return "\n".join(lines[start:])


def table_rows(text: str) -> list:
    """The rows of the Markdown tables in a text, as lists of trimmed cells, separators left out.
    """
    rows = []
    for line in text.split("\n"):
        if line.strip().startswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                rows.append(cells)
    return rows


def sentences(text: str) -> list:
    """The text's sentences, split after ``.``, ``!``, ``?``, or ``;`` and at line breaks."""
    return [part for line in text.split("\n") for part in re.split(r"(?<=[.!?;])\s+", line)
            if part.strip()]


class ReleaseStepsTests(unittest.TestCase):
    """Contract 9, the skill: the step ``version`` in "## Version release"."""

    @classmethod
    def setUpClass(cls):
        """Cuts the release steps and the patch releases out of SKILL.md; empty when missing."""
        body = read(SKILL)
        cls.release = section(body, "## Version release")
        cls.steps = section(cls.release, "### The release steps")
        cls.patch = section(cls.release, "### Patch releases (D75)")
        # The lines of the steps that are about the version PR: its step, command, or title.
        cls.version_lines = "\n".join(
            line for line in cls.steps.split("\n")
            if "raise-version" in line or "[version]" in line or "`version`" in line)

    def test_table_has_the_version_row_between_ready_and_version_tests(self):
        """One row of the steps' table names `` `version` `` in its first cell, after the Ready
        row and before the `` `version-tests` `` row."""
        rows = table_rows(self.steps)
        ready = [i for i, row in enumerate(rows) if "Ready" in row[0]]
        version = [i for i, row in enumerate(rows) if "`version`" in row[0]]
        tests = [i for i, row in enumerate(rows) if "`version-tests`" in row[0]]
        self.assertEqual((len(ready), len(version), len(tests)), (1, 1, 1), rows)
        self.assertLess(ready[0], version[0], rows)
        self.assertLess(version[0], tests[0], rows)

    def test_names_raise_version_and_the_title(self):
        """The release steps name ``raise-version --tag`` and ``[version] Raise the version to
        <tag>``."""
        self.assertIn("raise-version --tag", self.steps)
        self.assertIn(TITLE, self.steps)

    def test_says_no_role_runs_and_nothing_is_reviewed(self):
        """A sentence about the version PR says no role runs, and one says nothing in it is
        reviewed."""
        found = sentences(self.version_lines)
        self.assertTrue(any(re.search(r"(?i)\bno role\b", s) for s in found), self.version_lines)
        self.assertTrue(any(NO_REVIEW.search(s) for s in found), self.version_lines)

    def test_names_where_others_go(self):
        """raise-version's ``others``: a prototype goes to PM4, a test to TE5 or TE3, and a
        source file to ``[version] files`` through a ``[rules]`` PR."""
        lines = self.steps.split("\n")
        self.assertTrue(any(re.search(r"(?i)prototype", line) and "PM4" in line
                            for line in lines), self.steps)
        self.assertRegex(self.steps, r"\bTE5 or TE3\b|\bTE3 or TE5\b")
        self.assertTrue(any("[version] files" in line and "[rules]" in line for line in lines),
                        self.steps)

    def test_patch_releases_name_the_step(self):
        """"### Patch releases (D75)" names the step `` `version` `` or ``raise-version``."""
        self.assertNotEqual(self.patch, "")
        self.assertTrue("`version`" in self.patch or "raise-version" in self.patch, self.patch)


class Pm4Tests(unittest.TestCase):
    """Contract 9, PM4: the prototypes raise-version reported."""

    def test_pm4_updates_the_reported_prototypes(self):
        """A numbered step of "### PM4 Version" names raise-version and the prototypes."""
        pm4 = section(read(PRODUCT_MANAGER), "### PM4 Version")
        self.assertNotEqual(pm4, "")
        steps = [line for line in pm4.split("\n") if re.match(r"\s*\d+\.\s", line)]
        self.assertTrue(any("raise-version" in line and re.search(r"(?i)prototype", line)
                            for line in steps), pm4)


if __name__ == "__main__":
    unittest.main()
