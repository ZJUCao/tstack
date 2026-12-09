"""Text tests of the files step S4 changes besides the engine (step S4 contract 4; tstack #146).

Written from the step S4 contract (sections 4 and 6), tstack issue #146 (the rule's EN and ZH
text, Process, and its Enforced by), and F17 design 11's proposal P3 before the change. R25's
row lands with step S4, when the rule is whole:

- ``troy-mode/templates/rules.md`` and ``rules.zh-CN.md`` gain an R25 row between R24 and R26,
  so their R rows are R01 to R26 with no gap; the template comment says that R01 to R26 come
  from troy-mode, with no "except R25", and the change log's seed row says "Seeded with R01 to
  R26 from troy-mode.", with no "without R25".
- ``docs/troy-mode/requirements.md`` section 6 gains the same R25 row (ID, Rule, Type, Enforced
  by), and its mirror the Chinese one; init's ``test_rules_template`` checks that the template
  rows match these.
- Requirements 4.1 gains the row of ``principle-test-behavior-not-implementation`` right after
  ``principle-prove-it-works``'s, in both languages (F17's P3).

Planted bugs of the step S4 contract (section 6) caught here:

- "The R25 row missing in the ZH template": ``RulesTemplateTests.test_r_rows_are_r01_to_r26``
  and ``test_r25_cells`` (the ``rules.zh-CN.md`` subtests).
- "R25 with a wrong Type or Enforced by": ``RulesTemplateTests.test_r25_cells`` and
  ``RequirementsTests.test_section_6_holds_the_r25_row``.
- "R25 after R26": ``RulesTemplateTests.test_r_rows_are_r01_to_r26`` and
  ``RequirementsTests.test_section_6_holds_the_r25_row``.
- "'except R25' left in a template comment": ``RulesTemplateTests.test_comment_names_r01_to_
  r26``.
- "'without R25' in a seed row": ``RulesTemplateTests.test_seed_row_names_r01_to_r26``.
- "The 4.1 row missing": ``RequirementsTests.test_section_4_1_row_follows_prove_it_works``.

On ``origin/main`` (``f5ffcb8``) every test fails: no file has R25's row, and the templates
still say "except R25" and "without R25".

Step S5 (step S5 contract 10) adds R30 and R31 after R26, with R27 to R29 left for later steps:
the R rows become R01 to R26, R30, and R31, the comment "Rules R01 to R31 come from troy-mode,
except R27 to R29, which a later version adds.", and the seed row "Seeded with R01 to R31 from
troy-mode, without R27 to R29.". Step S6 (step S6 contract 9; tstack #148) adds R27 after
R26: the R rows become R01 to R27, R30, and R31, the comment "Rules R01 to R31 come from
troy-mode, except R28 and R29, which a later version adds.", and the seed row "Seeded with
R01 to R31 from troy-mode, without R28 and R29.", so this module now expects those; R25's
row and the words "except R25" and "without R25" are checked as before.

Step S7 (step S7 contract 9; tstack #149) adds R28 after R27: the R rows become R01 to R28,
R30, and R31, the comment "Rules R01 to R31 come from troy-mode, except R29, which a later
version adds.", and the seed row "Seeded with R01 to R31 from troy-mode, without R29.", with
the Chinese words in the mirror; this module now expects those.

Step S8 (step S8 contract 8.1 and 9; tstack #150) adds R29 after R28: the R rows become R01 to
R31 with no gap, the comment "Rules R01 to R31 come from troy-mode.", and the seed row "Seeded
with R01 to R31 from troy-mode.", with the Chinese words in the mirror; this module now
expects those, so its tests of the R rows, the comment, and the seed row fail on
``origin/main`` (``098d959``).

Run from the repository root:
python -m unittest discover -s troy-mode/dev/tests -p test_s4_files.py -v
"""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
TEMPLATES = REPO / "troy-mode" / "templates"
REQUIREMENTS = {"requirements.md": REPO / "docs" / "troy-mode" / "requirements.md",
                "requirements.zh-CN.md": REPO / "docs" / "troy-mode" / "requirements.zh-CN.md"}
# R25's Rule cells, word for word from tstack issue #146.
RULE_EN = ("A review lists the work that it leaves to a later PR under `Outside this PR:`, apart "
           "from its findings: one line each, with the change, the file and line or the section, "
           "and the role that makes it. Each line is a follow-up. troy-mode keeps it open from "
           "that comment until a merged PR names it on the `Follow-ups:` line of its "
           "description, a note for a later feature takes it over, or troy-mode drops it with a "
           "reason. `status`, the progress file, and the retrospective list every open "
           "follow-up.")
RULE_ZH = ("审查把留给以后 PR 的工作列在 `Outside this PR:` 下，不放进审查意见：每项一行，写明要做的"
           "修改、文件和行号或章节，以及由哪个角色来做。每一行是一个后续事项。troy-mode 从那条评论起把它"
           "记为未完成，直到某个已合并的 PR 在描述的 `Follow-ups:` 行里点名它、一条给后续功能的备注接手"
           "它，或者 troy-mode 写明理由放弃它。`status`、进度文件和回顾列出所有未完成的后续事项。")
ENFORCED_EN = "troy-mode: the reviewers' report field and the engine that reads it"
ENFORCED_ZH = "troy-mode：审查报告的字段和读取它的引擎"
# Per template: R25's six cells, the comment's range, the seed row's text, and the old words.
# The range and the seed row are step S8's (step S8 contract 8.1).
TEMPLATE_CASES = {
    "rules.md": (["R25", RULE_EN, "Process", ENFORCED_EN, "troy-mode", "{{init-date}}"],
                 "Rules R01 to R31 come from troy-mode.",
                 "Seeded with R01 to R31 from troy-mode.",
                 ("except R25", "without R25")),
    "rules.zh-CN.md": (["R25", RULE_ZH, "流程", ENFORCED_ZH, "troy-mode", "{{init-date}}"],
                       "R01 到 R31 来自 troy-mode。",
                       "初始化，包含来自 troy-mode 的 R01 到 R31。",
                       ("R25 除外", "不含 R25")),
}
# The R rows since step S8: R01 to R31 with no gap (R01 to R26, R30, and R31 after step S5;
# R01 to R27, R30, and R31 after step S6; R01 to R28, R30, and R31 after step S7).
R_IDS = [f"R{n:02d}" for n in range(1, 32)]
# Per requirements document: R25's row in section 6 and the new row of 4.1.
REQUIREMENTS_CASES = {
    "requirements.md": (
        f"| R25 | {RULE_EN} | Process | {ENFORCED_EN} |",
        "| `principle-test-behavior-not-implementation` | The Test Engineer's tests and the Test "
        "Manager's test review: a test checks what its case promises, no less and no more "
        "(F17) |"),
    "requirements.zh-CN.md": (
        f"| R25 | {RULE_ZH} | 流程 | {ENFORCED_ZH} |",
        "| `principle-test-behavior-not-implementation` | 测试工程师写的测试和测试经理的测试审查："
        "测试检查它的用例承诺的内容，不多也不少（F17） |"),
}
PROVE_ROW = "| `principle-prove-it-works` |"
R_ROW = re.compile(r"^\| (R\d{2}) \|")


def read(path: Path) -> str:
    """A file's text with LF line endings, or "" when it is missing."""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n") if path.is_file() else ""


def cells(line: str) -> list:
    """The cells of a Markdown table row, stripped."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def r_lines(text: str) -> list:
    """The lines of a text that are R rows, in order."""
    return [line for line in text.split("\n") if R_ROW.match(line)]


def section(text: str, prefix: str) -> str:
    """The lines from the heading that starts with ``prefix`` up to the next heading of the
    same or a higher level, or "" when there is no such heading."""
    lines = text.split("\n")
    level = len(prefix) - len(prefix.lstrip("#"))
    start = next((i for i, line in enumerate(lines) if line.startswith(prefix)), None)
    if start is None:
        return ""
    end = next((i for i in range(start + 1, len(lines))
                if re.match(r"^#{1,%d} " % level, lines[i])), len(lines))
    return "\n".join(lines[start + 1:end])


class RulesTemplateTests(unittest.TestCase):
    """R25's row, the template comment, and the seed row in both rules templates."""

    def test_r_rows_are_r01_to_r26(self):
        """Both templates hold the R rows R01 to R26, each once, in order, with no gap, and,
        since step S5, R30 and R31 after them; since step S6, R27 between R26 and R30; since
        step S7, R28 after R27; since step S8, R29 after R28."""
        for name in TEMPLATE_CASES:
            with self.subTest(template=name):
                ids = [R_ROW.match(line).group(1) for line in r_lines(read(TEMPLATES / name))]
                self.assertEqual(ids, R_IDS)

    def test_r25_cells(self):
        """R25's row: the issue's rule text, Process (流程), the reviewers' report field and the
        engine that reads it, troy-mode, and ``{{init-date}}``."""
        for name, (row, *_) in TEMPLATE_CASES.items():
            with self.subTest(template=name):
                found = [cells(line) for line in r_lines(read(TEMPLATES / name))
                         if line.startswith("| R25 |")]
                self.assertEqual(found, [row])

    def test_comment_names_r01_to_r26(self):
        """The template comment says that R01 to R26 come from troy-mode (R01 to R31 except R27
        to R29 since step S5, except R28 and R29 since step S6, except R29 since step S7, and
        with no exception since step S8), and no text of the template still makes R25 an
        exception."""
        for name, (_, comment, _, old) in TEMPLATE_CASES.items():
            with self.subTest(template=name):
                text = read(TEMPLATES / name)
                first = re.search(r"<!-- template:.*?-->", text, flags=re.S)
                self.assertIsNotNone(first, f"{name} has no template comment")
                self.assertIn(comment, first.group(0))
                self.assertNotIn(old[0], text)

    def test_seed_row_names_r01_to_r26(self):
        """The change log's 1.0 row says "Seeded with R01 to R26 from troy-mode." (初始化，包含来自
        troy-mode 的 R01 到 R26。), since step S5 "Seeded with R01 to R31 from troy-mode, without
        R27 to R29." (初始化，包含来自 troy-mode 的 R01 到 R31，不含 R27 到 R29。), since step S6
        "Seeded with R01 to R31 from troy-mode, without R29." (初始化，包含来自 troy-mode 的
        R01 到 R31，不含 R28 和 R29。), since step S7 "Seeded with R01 to R31 from troy-mode,
        without R29." (初始化，包含来自 troy-mode 的 R01 到 R31，不含 R29。), since step S8
        "Seeded with R01 to R31 from troy-mode." (初始化，包含来自 troy-mode 的 R01 到 R31。),
        and no text of the template says "without R25"."""
        for name, (_, _, seed, old) in TEMPLATE_CASES.items():
            with self.subTest(template=name):
                text = read(TEMPLATES / name)
                rows = [cells(line) for line in text.split("\n") if line.startswith("| 1.0 |")]
                self.assertEqual(rows, [["1.0", "{{init-date}}", seed]])
                self.assertNotIn(old[1], text)


class RequirementsTests(unittest.TestCase):
    """R25's row in requirements section 6 and the card's row in 4.1, in both languages."""

    def test_section_6_holds_the_r25_row(self):
        """Section 6 holds R25's row word for word, once, right after R24 and right before
        R26."""
        for name, (row, _) in REQUIREMENTS_CASES.items():
            with self.subTest(document=name):
                lines = r_lines(section(read(REQUIREMENTS[name]), "## 6."))
                ids = [R_ROW.match(line).group(1) for line in lines]
                self.assertEqual([line.strip() for line in lines].count(row), 1)
                self.assertEqual(ids.count("R25"), 1, ids)
                self.assertEqual(ids[ids.index("R25") - 1:ids.index("R25") + 2],
                                 ["R24", "R25", "R26"])

    def test_section_4_1_row_follows_prove_it_works(self):
        """The row of ``principle-test-behavior-not-implementation`` comes right after
        ``principle-prove-it-works``'s in the table of section 4.1, word for word."""
        for name, (_, row) in REQUIREMENTS_CASES.items():
            with self.subTest(document=name):
                lines = section(read(REQUIREMENTS[name]), "### 4.1 ").split("\n")
                at = next((i for i, line in enumerate(lines) if line.startswith(PROVE_ROW)),
                          None)
                self.assertIsNotNone(at, f"{name} 4.1 has no principle-prove-it-works row")
                self.assertLess(at + 1, len(lines))
                self.assertEqual(lines[at + 1].strip(), row)


if __name__ == "__main__":
    unittest.main()
