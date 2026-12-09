"""Text tests of the files step S5 changes besides the engine (step S5 contracts 10 to 12).

Written from the step S5 contract (contracts 10, 11, and 12), the plan after v0.2 (section 4.5,
its "Files", P1, and D300, D302), and tstack issues #151 and #152 (each rule's EN and ZH text,
Process, and its Enforced by) before the change:

- ``troy-mode/templates/rules.md`` and ``rules.zh-CN.md`` gain R30's and R31's rows right after
  R26, so their R rows are R01 to R26, R30, and R31 (R27 to R29 come with later steps); the
  template comment says "Rules R01 to R31 come from troy-mode, except R27 to R29, which a later
  version adds." and the change log's seed row "Seeded with R01 to R31 from troy-mode, without
  R27 to R29.", with the Chinese words in the mirror (contract 10).
- ``docs/troy-mode/requirements.md`` section 6 and its mirror gain R30's and R31's rows with the
  same ID, Type, and Enforced by, after R26 (contract 10; plan P1).
- The entry skill's sections "Bug fix", "Disputed test", "A rule for every project (D83)", and
  "Requirement change" name the plan PR, the Test Manager's ruling, provisional IDs, and the
  architecture PR that waits for Troy (W2); the Product Manager's W2 row covers each change of
  the architecture outside a rule Troy approved (contract 11; D300).
- The plugin's version rises to 0.25.0 (contract 12).

Planted slips caught here (the plan's planted bugs for S5 are engine bugs, caught in the flow
tests; these are the file slips):

- "R30 or R31 missing in the ZH template", "R30 or R31 with a wrong Type or Enforced by", or "a
  rule text that is not the issue's": ``RulesTemplateTests.test_r30_and_r31_cells``;
- "R30 or R31 before R26", "a gap left open at R27 filled with a row": ``RulesTemplateTests.
  test_r_rows_are_r01_to_r26_r30_and_r31`` and ``RequirementsTests``;
- "the old range left in the comment or the seed row": ``RulesTemplateTests.test_comment_and_
  seed_row``;
- "a skill section without the plan PR's titles, branch, Troy's options, or its waits":
  ``SkillTests.test_bug_fix_names_the_plan_pr``;
- "the requirement change flow still escalating the architecture (W6)": ``SkillTests.test_
  requirement_change_waits_on_the_architecture_pr``;
- "the W2 row unchanged": ``ProductManagerTests``;
- "the plugin version not raised": ``PluginVersionTests``.

On ``origin/main`` (``eb89d33``) every test fails: no file has R30's or R31's row, the templates
still say R01 to R26, the skill and the Product Manager's file are as before, and the plugin is
0.24.0. Only one subtest passes there: "Requirement change" already names
``[docs] Change the architecture for <ID>``.

Step S6 (step S6 contract 9; tstack #148) adds R27's row between R26 and R30, so the R rows
become R01 to R27, R30, and R31, the comment "Rules R01 to R31 come from troy-mode, except R28
and R29, which a later version adds.", and the seed row "Seeded with R01 to R31 from
troy-mode, without R28 and R29.", with the Chinese words in the mirror; this module now
expects those. R30's and R31's rows are checked as before.

Step S7 (step S7 contract 9; tstack #149) adds R28 after R27: the R rows become R01 to R28,
R30, and R31, the comment "Rules R01 to R31 come from troy-mode, except R29, which a later
version adds.", and the seed row "Seeded with R01 to R31 from troy-mode, without R29.", with
the Chinese words in the mirror; this module now expects those.

Step S8 (step S8 contract 8.1 and 9; tstack #150) adds R29 after R28: the R rows become R01 to
R31 with no gap, the comment "Rules R01 to R31 come from troy-mode.", and the seed row "Seeded
with R01 to R31 from troy-mode.", with the Chinese words in the mirror; this module now
expects those, so its tests of the R rows, the comment, and section 6 fail on ``origin/main``
(``098d959``).

Run from the repository root:
python -m unittest discover -s troy-mode/dev/tests -p test_s5_files.py -v
"""

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
TEMPLATES = REPO / "troy-mode" / "templates"
REQUIREMENTS = {"rules.md": REPO / "docs" / "troy-mode" / "requirements.md",
                "rules.zh-CN.md": REPO / "docs" / "troy-mode" / "requirements.zh-CN.md"}
SKILL = REPO / "skills" / "troy-mode" / "SKILL.md"
PRODUCT_MANAGER = REPO / "troy-mode" / "roles" / "product-manager.md"
PLUGIN_JSON = REPO / ".claude-plugin" / "plugin.json"

# R30's and R31's Rule cells, word for word from tstack issues #151 and #152.
R30_EN = ("When a bug's fix needs an approved architecture, ADR, interface design, or test plan to "
          "change, such as a security finding against a risk Troy accepted, the Architect plans "
          "every document and test change in one run, and one `[docs]` PR holds all the document "
          "changes, ahead of PR A. Troy decides once, on that PR, when it changes the architecture "
          "or a point Troy decided. PR A then holds the reproduction test with the changes to "
          "existing tests, and PR B the fix.")
R30_ZH = ("修复一个 bug 需要改动已批准的架构、ADR、接口设计或测试方案时（例如安全审查发现的问题正是 Troy "
          "接受过的风险），由架构师在一次运行里规划所有文档和测试的改动，并在 PR A 之前用一个 `[docs]` PR "
          "承载全部文档改动。这个 PR 改动架构或 Troy 做过的决定时，Troy 只在这个 PR 上决定一次。之后 PR A "
          "包含重现测试和对已有测试的改动，PR B 包含修复。")
R31_EN = ("When a role finds a test wrong after its feature's tests have merged, the Test Manager "
          "rules on it before the test or the code changes, at stage 5, at stage 6, or after "
          "acceptance; the Product Manager never decides it. A wrong test is fixed in the "
          "feature's test-fix PR, whose description opens with the ruling. Wrong code goes back to "
          "the Developer before the implementation merges, and to the bug flow after it has "
          "merged.")
R31_ZH = ("功能的测试合入之后，如果某个角色发现其中某个测试有错，要先由测试经理裁定，再改测试或代码，第 5 "
          "阶段、第 6 阶段和验收之后都一样；产品经理不能自己决定。测试有错，就在这个功能的 test-fix PR 里修"
          "正，PR 描述以这个裁定开头。代码有错：实现合入之前交回开发工程师，合入之后走修 bug 流程。")
# Per language: (rule, Type, Enforced by) of R30 and R31 (contract 10).
ROWS = {
    "rules.md": {"R30": (R30_EN, "Process", "troy-mode: the engine keeps the order"),
                 "R31": (R31_EN, "Process", "troy-mode")},
    "rules.zh-CN.md": {"R30": (R30_ZH, "流程", "troy-mode：引擎保证顺序"),
                       "R31": (R31_ZH, "流程", "troy-mode")},
}
# Per template: the comment's words and the seed row's text (contract 10), as step S8 changes
# them (step S8 contract 8.1; steps S6 and S7 changed them before).
COMMENTS = {
    "rules.md": ("Rules R01 to R31 come from troy-mode.",
                 "Seeded with R01 to R31 from troy-mode."),
    "rules.zh-CN.md": ("R01 到 R31 来自 troy-mode。",
                       "初始化，包含来自 troy-mode 的 R01 到 R31。"),
}
OLD_RANGES = {"rules.md": ("Rules R01 to R26 come from troy-mode.", "Seeded with R01 to R26"),
              "rules.zh-CN.md": ("R01 到 R26 来自 troy-mode。", "的 R01 到 R26。")}
# The R rows since step S8 (step S8 contract 8.1): R01 to R31 with no gap.
R_IDS = [f"R{n:02d}" for n in range(1, 32)]
R_ROW = re.compile(r"^\| (R\d{2}) \|")
W2_ROW = "| W2 | The architecture, and each change of it outside a rule Troy approved | The same |"


def read(path: Path) -> str:
    """A file's text with LF line endings, or "" when it is missing."""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n") if path.is_file() else ""


def cells(line: str) -> list:
    """The cells of a Markdown table row, stripped."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def r_lines(text: str) -> list:
    """The lines of a text that are R rows, in order."""
    return [line for line in text.split("\n") if R_ROW.match(line)]


def section(text: str, heading: str) -> str:
    """The lines under the heading line that equals ``heading``, or starts with it followed by a
    space, up to the next heading of the same or a higher level; "" without it."""
    lines = text.split("\n")
    level = len(heading) - len(heading.lstrip("#"))
    start = next((i for i, line in enumerate(lines)
                  if line == heading or line.startswith(heading + " ")), None)
    if start is None:
        return ""
    end = next((i for i in range(start + 1, len(lines))
                if re.match(r"^#{1,%d} " % level, lines[i])), len(lines))
    return "\n".join(lines[start + 1:end])


class RulesTemplateTests(unittest.TestCase):
    """R30's and R31's rows, the template comment, and the seed row (step S5 contract 10)."""

    def test_r_rows_are_r01_to_r26_r30_and_r31(self):
        """Both templates hold R01 to R26, then R30 and R31, each once, in order; since step S6,
        R27 between R26 and R30, since step S7, R28 after R27, and since step S8, R29 after
        R28."""
        for name in ROWS:
            with self.subTest(template=name):
                ids = [R_ROW.match(line).group(1) for line in r_lines(read(TEMPLATES / name))]
                self.assertEqual(ids, R_IDS)

    def test_r30_and_r31_cells(self):
        """Each row: the issue's rule text, Process (流程), its Enforced by, troy-mode, and
        ``{{init-date}}``, as R26's row has its six columns."""
        for name, rows in ROWS.items():
            lines = r_lines(read(TEMPLATES / name))
            for rule_id, (text, kind, by) in rows.items():
                with self.subTest(template=name, rule=rule_id):
                    found = [cells(line) for line in lines if line.startswith(f"| {rule_id} |")]
                    self.assertEqual(found, [[rule_id, text, kind, by, "troy-mode",
                                              "{{init-date}}"]])

    def test_comment_and_seed_row(self):
        """The first template comment says that R01 to R31 come from troy-mode (except R27 to R29
        until step S6, R28 and R29 until step S7, and R29 until step S8); the change log's 1.0
        row says it was seeded with R01 to R31 (without R29 until step S8); the old range R01 to
        R26 is gone."""
        for name, (comment, seed) in COMMENTS.items():
            with self.subTest(template=name):
                text = read(TEMPLATES / name)
                first = re.search(r"<!-- template:.*?-->", text, flags=re.S)
                self.assertIsNotNone(first, f"{name} has no template comment")
                self.assertIn(comment, first.group(0))
                rows = [cells(line) for line in text.split("\n") if line.startswith("| 1.0 |")]
                self.assertEqual(rows, [["1.0", "{{init-date}}", seed]])
                for old in OLD_RANGES[name]:
                    self.assertNotIn(old, text)


class RequirementsTests(unittest.TestCase):
    """R30's and R31's rows in requirements section 6, in both languages (contract 10; P1)."""

    def test_section_6_holds_r30_and_r31(self):
        """Section 6 holds R01 to R26, then R30 and R31, each once (since step S6, with R27
        between R26 and R30, since step S7, R28 after R27, and since step S8, R29 after R28);
        R30's and R31's Type and Enforced by are the templates', and their Rule cells hold the
        issues' texts."""
        for name, rows in ROWS.items():
            lines = r_lines(section(read(REQUIREMENTS[name]), "## 6."))
            with self.subTest(document=REQUIREMENTS[name].name):
                self.assertEqual([R_ROW.match(line).group(1) for line in lines], R_IDS)
            for rule_id, (text, kind, by) in rows.items():
                with self.subTest(document=REQUIREMENTS[name].name, rule=rule_id):
                    found = [cells(line) for line in lines if line.startswith(f"| {rule_id} |")]
                    self.assertEqual(len(found), 1, found)
                    self.assertEqual(found[0][2:4], [kind, by])
                    self.assertIn(text, found[0][1])


class SkillTests(unittest.TestCase):
    """The entry skill's sections for the plan PR, rulings, provisional IDs, and the architecture
    PR (step S5 contract 11)."""

    @classmethod
    def setUpClass(cls):
        """Reads the skill once."""
        cls.text = read(SKILL)

    def assert_has(self, heading: str, words) -> str:
        """Asserts that the section exists and holds each of the words; returns its text."""
        text = section(self.text, heading)
        self.assertNotEqual(text, "", f"the skill has no section {heading!r}")
        for word in words:
            with self.subTest(section=heading, word=word):
                self.assertIn(word, text)
        return text

    def test_bug_fix_names_the_plan_pr(self):
        """"Bug fix": the plan PR's branch and both titles, Troy's three options, its waits W2 and
        W6, and R30."""
        self.assert_has("## Bug fix", (
            "troy-mode/b<n>-plan", "[docs] Change the architecture for B<n>",
            "[docs] Change the documents for B<n>", "fix now, keep the risk, or fix in a patch",
            "W2", "W6", "R30"))

    def test_disputed_test_records_the_ruling(self):
        """"Disputed test": ``Test Manager's ruling:``, ``status --note``, and R31, and the Test
        Manager rules also after the feature's tests merged."""
        text = self.assert_has("### Disputed test",
                               ("Test Manager's ruling:", "status --note", "R31"))
        self.assertRegex(text, r"tests\b[^.\n]*\bmerged")

    def test_test_fix_pr_opens_with_the_ruling(self):
        """"Disputed test": the step for a wrong test says that the test-fix PR's description
        opens with ``Test Manager's ruling:`` (R31). Added after a planted bug that dropped it
        from that step went uncaught, since step 1 also names the words."""
        text = self.assert_has("### Disputed test", ())
        steps = [line for line in text.split("\n") if line.startswith("3. **The test is wrong:**")]
        self.assertEqual(len(steps), 1, steps)
        self.assertIn("opens with `Test Manager's ruling:`", steps[0])

    def test_rule_for_every_project_names_provisional_ids(self):
        """"A rule for every project (D83)" says that the R IDs are provisional."""
        self.assert_has("### A rule for every project (D83)", ("provisional",))

    def test_requirement_change_waits_on_the_architecture_pr(self):
        """"Requirement change": the architecture PR's title and W2, and no escalation of the
        architecture change before it (D300)."""
        text = self.assert_has("## Requirement change",
                               ("[docs] Change the architecture for <ID>", "W2"))
        self.assertNotIn("escalate it (W6)", text)


class ProductManagerTests(unittest.TestCase):
    """The Product Manager's wait W2 (step S5 contract 11; D300)."""

    def test_w2_row(self):
        """W2's row covers the architecture and each change of it outside a rule Troy approved."""
        rows = [line.strip() for line in read(PRODUCT_MANAGER).split("\n")
                if line.startswith("| W2 |")]
        self.assertEqual(rows, [W2_ROW])


class PluginVersionTests(unittest.TestCase):
    """The plugin's version (step S5 contract 12)."""

    def test_version_is_at_least_0_25_0(self):
        """Step S5 raises the minor version to 0.25.0; a later step raises it further."""
        version = json.loads(read(PLUGIN_JSON))["version"]
        match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
        self.assertIsNotNone(match, version)
        self.assertEqual(int(match.group(1)), 0, version)
        self.assertGreaterEqual(int(match.group(2)), 25, version)


if __name__ == "__main__":
    unittest.main()
