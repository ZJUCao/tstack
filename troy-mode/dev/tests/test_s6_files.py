"""Text tests of the files step S6 changes besides the code (step S6 contracts 9 to 11).

Written from the step S6 contract (contracts 9, 10, and 11), the plan after v0.2 (section 4.6,
the S6 row of section 5.2, P1's R27 row, and D299), and tstack issue #148 (R27's EN and ZH text,
its Type, and its Enforced by) before the change:

- ``troy-mode/templates/rules.md`` and ``rules.zh-CN.md`` gain R27's row right after R26 and
  before R30, so their R rows are R01 to R27, R30, and R31; the template comment says "Rules R01
  to R31 come from troy-mode, except R28 and R29, which a later version adds." and the change
  log's seed row "Seeded with R01 to R31 from troy-mode, without R29.", with the Chinese
  words in the mirror (contract 9).
- ``docs/troy-mode/requirements.md`` section 6 and its mirror gain R27's row with the same ID,
  Type, and Enforced by, after R26 and before R30 (contract 9; plan P1).
- The guide's range texts become "R01 to R27, R30, and R31" (``06-rules.md``,
  ``08-reference.md``'s heading 8.7, ``README.md``) and "R01 到 R27、R30 和 R31" in the mirrors
  (contract 9).
- ``troy-mode/templates/pull-request.md`` gains a section ``## Model fix`` between ``## Checks``
  and ``## Soft-limit reason`` with one ``{{...}}`` marker, and its template comment a line about
  the model fix; the entry skill's "Bug fix" step "PR A" names ``reports/model-fix.patch``, the
  ``## Model fix`` section, "each round", and R27; the guide's pages 04 and 08 (and mirrors)
  mention the model fix and R27 (contract 10).
- The plugin's version rises to 0.26.0 (contract 11).

Slips caught here (the plan's planted bugs for S6 are code bugs, caught in the checks, flow, and
pack tests; these are the file slips):

- "R27 missing in the ZH template", "R27 with a wrong Type or Enforced by", or "a rule text that
  is not the issue's": ``RulesTemplateTests.test_r27_cells``;
- "R27 after R30", "R28 or R29 filled with a row": ``RulesTemplateTests.test_r_rows_are_r01_to_
  r27_r30_and_r31`` and ``RequirementsTests``;
- "the old range left in the comment or the seed row": ``RulesTemplateTests.test_comment_and_
  seed_row``;
- "a guide page still saying R01 to R26, R30, and R31": ``GuideRangeTests``;
- "the guide's sentence on the patch dropped from PR A": ``GuideModelFixTests.test_page_04_
  puts_the_patch_under_model_fix``, added after this slip went uncaught;
- "the PR template's section in the wrong place, or without its marker or comment line":
  ``PullRequestTemplateTests``;
- "the skill's PR A step without the patch, its section, its refresh, or R27": ``SkillTests``;
- "the plugin version not raised": ``PluginVersionTests``.

On ``origin/main`` (``b498ad4``) every test fails: no file has R27's row, the templates and the
guide still name the old ranges, nothing mentions the model fix, and the plugin is 0.25.0.

Step S7 (step S7 contract 9; tstack #149) adds R28 after R27: the R rows become R01 to R28,
R30, and R31, the comment "Rules R01 to R31 come from troy-mode, except R29, which a later
version adds.", and the seed row "Seeded with R01 to R31 from troy-mode, without R29.", with
the Chinese words in the mirror; this module now expects those.

Step S8 (step S8 contract 8.1 and 9; tstack #150) adds R29 after R28: the R rows become R01 to
R31 with no gap, the comment "Rules R01 to R31 come from troy-mode.", and the seed row "Seeded
with R01 to R31 from troy-mode.", with the Chinese words in the mirror; the guide says "R01 to
R31" ("R01 到 R31") and 8.7's heading "## 8.7 Rules R01 to R31". This module now expects those,
so its tests of the R rows, the comment, section 6, and the guide's ranges fail on
``origin/main`` (``098d959``).

Run from the repository root:
python -m unittest discover -s troy-mode/dev/tests -p test_s6_files.py -v
"""

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
TEMPLATES = REPO / "troy-mode" / "templates"
GUIDE = REPO / "docs" / "troy-mode" / "guide"
REQUIREMENTS = {"rules.md": REPO / "docs" / "troy-mode" / "requirements.md",
                "rules.zh-CN.md": REPO / "docs" / "troy-mode" / "requirements.zh-CN.md"}
PR_TEMPLATE = TEMPLATES / "pull-request.md"
SKILL = REPO / "skills" / "troy-mode" / "SKILL.md"
PLUGIN_JSON = REPO / ".claude-plugin" / "plugin.json"

# R27's Rule cells, word for word from tstack issue #148.
R27_EN = ("A bug's test PR (`[B<n> A/B test]`) carries a model fix in its description: one patch "
          "that fixes the bug as the design and the Test Manager's triage say, and changes only "
          "files that a fix PR may change. With the patch applied, every test of the bug passes, "
          "and every other test that must pass still passes. The model fix never merges: the "
          "Developer writes the fix in PR B.")
R27_ZH = ("bug 的测试 PR（`[B<n> A/B test]`）在描述里附上一个模型修复：一个补丁，按设计和测试经理的分类"
          "结论修复这个 bug，并且只改修复 PR 可以改的文件。打上这个补丁后，这个 bug 的每个测试都通过，"
          "其他每个必须通过的测试也仍然通过。模型修复永远不合入：真正的修复由开发工程师在 PR B 里写。")
# Per language: R27's (rule, Type, Enforced by) (contract 9).
ROWS = {
    "rules.md": (R27_EN, "Hard", "CI; the Test Manager and the Code Reviewer review the patch"),
    "rules.zh-CN.md": (R27_ZH, "硬", "CI；测试经理和代码审查员审查补丁"),
}
# Per template: the comment's words, the seed row's text, and step S5's words (contract 9).
COMMENTS = {
    "rules.md": ("Rules R01 to R31 come from troy-mode.",
                 "Seeded with R01 to R31 from troy-mode.",
                 ("except R27 to R29", "without R27 to R29", "except R28 and R29",
                  "without R28 and R29", "except R29", "without R29")),
    "rules.zh-CN.md": ("R01 到 R31 来自 troy-mode。",
                       "初始化，包含来自 troy-mode 的 R01 到 R31。",
                       ("R27 到 R29 除外", "不含 R27 到 R29", "R28 和 R29 除外", "不含 R28 和 R29",
                        "R29 除外", "不含 R29")),
}
# R01 to R31 since step S8 (step S8 contract 8.1); R01 to R28, R30, and R31 until then.
R_IDS = [f"R{n:02d}" for n in range(1, 32)]
R_ROW = re.compile(r"^\| (R\d{2}) \|")
# Per guide page: the new range text and the old one (contract 9).
# The new range is step S8's (step S8 contract 8.3), "R01 to R28, R30, and R31" until then.
EN_RANGE = ("R01 to R31", "R01 to R27, R30, and R31")
ZH_RANGE = ("R01 到 R31", "R01 到 R27、R30 和 R31")
GUIDE_RANGES = {
    "06-rules.md": EN_RANGE, "06-rules.zh-CN.md": ZH_RANGE,
    "08-reference.md": EN_RANGE, "08-reference.zh-CN.md": ZH_RANGE,
    "README.md": EN_RANGE, "README.zh-CN.md": ZH_RANGE,
}
REFERENCE_HEADING = "## 8.7 Rules R01 to R31"
# The PR template's sections, in order (contract 10).
PR_SECTIONS = ["## Why", "## What", "## Checks", "## Model fix", "## Soft-limit reason"]
# The words of the PR template comment's new line, and of the skill's step "PR A" (contract 10).
COMMENT_WORDS = ("[B12 A/B test]", "reports/model-fix.patch", "```diff", "each round", "R27")
DROP = re.compile(r"(?i)\bother PRs? drops?\b")
SKILL_WORDS = ("reports/model-fix.patch", "## Model fix", "each round", "R27")
MARKER = re.compile(r"\{\{.*?\}\}")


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
                  if line.rstrip() == heading or line.startswith(heading + " ")), None)
    if start is None:
        return ""
    end = next((i for i in range(start + 1, len(lines))
                if re.match(r"^#{1,%d} " % level, lines[i])), len(lines))
    return "\n".join(lines[start + 1:end])


def numbered_step(text: str, name: str) -> str:
    """The item of a numbered list whose text starts with ``**<name>.**``, with its indented
    lines and sub-items, up to the next item or unindented line; "" without it."""
    lines = text.split("\n")
    start = next((i for i, line in enumerate(lines)
                  if re.match(r"^\d+\. \*\*%s\.\*\*" % re.escape(name), line)), None)
    if start is None:
        return ""
    end = start + 1
    while end < len(lines):
        line = lines[end]
        follows = end + 1 < len(lines) and lines[end + 1].startswith((" ", "\t"))
        if not (line.startswith((" ", "\t")) or (line.strip() == "" and follows)):
            break
        end += 1
    return "\n".join(lines[start:end])


class RulesTemplateTests(unittest.TestCase):
    """R27's row, the template comment, and the seed row (step S6 contract 9)."""

    def test_r_rows_are_r01_to_r27_r30_and_r31(self):
        """Both templates hold R01 to R27, then R30 and R31, each once, in order: R27 right after
        R26 and before R30, and no row for R29; since step S7, R28 between R27 and R30, and
        since step S8, R29 between R28 and R30, so the rows are R01 to R31."""
        for name in ROWS:
            with self.subTest(template=name):
                ids = [R_ROW.match(line).group(1) for line in r_lines(read(TEMPLATES / name))]
                self.assertEqual(ids, R_IDS)

    def test_r27_cells(self):
        """R27's row: the issue's rule text, Hard (硬), "CI; the Test Manager and the Code
        Reviewer review the patch" (CI；测试经理和代码审查员审查补丁), troy-mode, and
        ``{{init-date}}``."""
        for name, (text, kind, by) in ROWS.items():
            with self.subTest(template=name):
                found = [cells(line) for line in r_lines(read(TEMPLATES / name))
                         if line.startswith("| R27 |")]
                self.assertEqual(found, [["R27", text, kind, by, "troy-mode", "{{init-date}}"]])

    def test_comment_and_seed_row(self):
        """The first template comment says that R01 to R31 come from troy-mode (except R28 and
        R29 until step S7, except R29 until step S8); the change log's 1.0 row says it was
        seeded with R01 to R31 (without R29 until step S8); step S5's, step S6's, and step S7's
        words are gone."""
        for name, (comment, seed, old) in COMMENTS.items():
            with self.subTest(template=name):
                text = read(TEMPLATES / name)
                first = re.search(r"<!-- template:.*?-->", text, flags=re.S)
                self.assertIsNotNone(first, f"{name} has no template comment")
                self.assertIn(comment, first.group(0))
                rows = [cells(line) for line in text.split("\n") if line.startswith("| 1.0 |")]
                self.assertEqual(rows, [["1.0", "{{init-date}}", seed]])
                for words in old:
                    self.assertNotIn(words, text)


class RequirementsTests(unittest.TestCase):
    """R27's row in requirements section 6, in both languages (step S6 contract 9; plan P1)."""

    def test_section_6_holds_r27(self):
        """Section 6 holds R01 to R27 (R28 too since step S7, R29 since step S8), then R30 and
        R31, each once; R27's Type and Enforced by are the templates', and its Rule cell holds
        the issue's text."""
        for name, (text, kind, by) in ROWS.items():
            lines = r_lines(section(read(REQUIREMENTS[name]), "## 6."))
            with self.subTest(document=REQUIREMENTS[name].name):
                self.assertEqual([R_ROW.match(line).group(1) for line in lines], R_IDS)
                found = [cells(line) for line in lines if line.startswith("| R27 |")]
                self.assertEqual(len(found), 1, found)
                self.assertEqual(found[0][2:4], [kind, by])
                self.assertIn(text, found[0][1])


class GuideRangeTests(unittest.TestCase):
    """The guide's range texts (step S6 contract 9)."""

    def test_pages_name_the_new_range(self):
        """``06-rules``, ``08-reference``, and ``README`` say "R01 to R31" ("R01 到 R31" in the
        mirrors) since step S8 ("R01 to R28, R30, and R31" in step S7), and no longer "R01 to
        R27, R30, and R31", the range of step S6."""
        for name, (new, old) in GUIDE_RANGES.items():
            with self.subTest(page=name):
                text = read(GUIDE / name)
                self.assertNotEqual(text, "", f"{name} is missing")
                self.assertIn(new, text)
                self.assertNotIn(old, text)

    def test_reference_heading(self):
        """Section 8.7's heading is "## 8.7 Rules R01 to R31" since step S8 (with "R01 to R28,
        R30, and R31" in step S7); the mirror's 8.7 heading names "R01 到 R31"."""
        for name, want in (("08-reference.md", EN_RANGE[0]),
                           ("08-reference.zh-CN.md", ZH_RANGE[0])):
            with self.subTest(page=name):
                headings = [line.rstrip() for line in read(GUIDE / name).split("\n")
                            if line.startswith("## 8.7 ")]
                self.assertEqual(len(headings), 1, headings)
                self.assertIn(want, headings[0])
                if name == "08-reference.md":
                    self.assertEqual(headings[0], REFERENCE_HEADING)

    def test_reference_table_lists_r27(self):
        """The table under 8.7, which its heading names, lists R01 to R27, then R30 and R31,
        each once, in order: R27 right after R26, since step S7 R28 after R27, and since step S8
        R29 after R28."""
        for name in ("08-reference.md", "08-reference.zh-CN.md"):
            with self.subTest(page=name):
                lines = r_lines(section(read(GUIDE / name), "## 8.7"))
                self.assertEqual([R_ROW.match(line).group(1) for line in lines], R_IDS)


class GuideModelFixTests(unittest.TestCase):
    """The guide's pages 04 and 08 mention the model fix and R27 (step S6 contract 10)."""

    def test_pages_mention_the_model_fix_and_r27(self):
        """``04-*.md`` and ``08-reference.md`` say "model fix" and R27; their mirrors "模型修复"
        and R27."""
        pages = sorted(GUIDE.glob("04-*.md")) + [GUIDE / "08-reference.md",
                                                  GUIDE / "08-reference.zh-CN.md"]
        names = sorted(path.name for path in pages)
        self.assertEqual(len(names), 4, names)
        for path in pages:
            zh = path.name.endswith(".zh-CN.md")
            with self.subTest(page=path.name):
                text = read(path)
                if zh:
                    self.assertIn("模型修复", text)
                else:
                    self.assertIn("model fix", text.lower())
                self.assertIn("R27", text)

    def test_page_04_puts_the_patch_under_model_fix(self):
        """In ``04-*.md`` and its mirror, the PR A item says where the patch goes (``## Model
        fix``), that CI applies it, and R27. Added after the planted slip "the guide's sentence
        on the patch dropped" went uncaught: the page still said "model fix" elsewhere."""
        pages = sorted(GUIDE.glob("04-*.md"))
        self.assertEqual(len(pages), 2, [path.name for path in pages])
        for path in pages:
            with self.subTest(page=path.name):
                items = [line for line in read(path).splitlines()
                         if re.match(r"\d+\. \*\*PR A\*\*", line)]
                self.assertEqual(len(items), 1, items)
                for word in ("`## Model fix`", "CI", "R27"):
                    self.assertIn(word, items[0])


class PullRequestTemplateTests(unittest.TestCase):
    """The PR template's ``## Model fix`` section and its comment line (step S6 contract 10)."""

    @classmethod
    def setUpClass(cls):
        """Reads the template once."""
        cls.text = read(PR_TEMPLATE)

    def test_sections_in_order(self):
        """The sections are Why, What, Checks, Model fix, and Soft-limit reason, in that order:
        ``## Model fix`` right after ``## Checks`` and before ``## Soft-limit reason``."""
        headings = [line.rstrip() for line in self.text.split("\n") if line.startswith("## ")]
        self.assertEqual(headings, PR_SECTIONS)

    def test_model_fix_section_holds_one_marker(self):
        """The ``## Model fix`` section holds exactly one ``{{...}}`` marker."""
        text = section(self.text, "## Model fix")
        self.assertEqual(len(MARKER.findall(text)), 1, text)

    def test_comment_line_names_the_model_fix(self):
        """One line of the template comment names ``[B12 A/B test]``,
        ``reports/model-fix.patch``, a ```` ```diff ```` block, "each round", and R27, and says
        that other PRs drop the section."""
        comment = re.search(r"<!--.*?-->", self.text, flags=re.S)
        self.assertIsNotNone(comment, "pull-request.md has no template comment")
        lines = [line for line in comment.group(0).split("\n")
                 if "reports/model-fix.patch" in line]
        self.assertNotEqual(lines, [], "no comment line names reports/model-fix.patch")
        whole = [line for line in lines
                 if all(word in line for word in COMMENT_WORDS) and DROP.search(line)]
        self.assertEqual(len(whole), 1, lines)


class SkillTests(unittest.TestCase):
    """The entry skill's "Bug fix" step "PR A" (step S6 contract 10)."""

    def test_pr_a_step_carries_the_model_fix(self):
        """Step "PR A" of section "Bug fix" names ``reports/model-fix.patch``, the description's
        ``## Model fix`` section, "each round", and R27."""
        bug_fix = section(read(SKILL), "## Bug fix")
        self.assertNotEqual(bug_fix, "", "the skill has no section 'Bug fix'")
        step = numbered_step(bug_fix, "PR A")
        self.assertNotEqual(step, "", "section 'Bug fix' has no step 'PR A'")
        for word in SKILL_WORDS:
            with self.subTest(word=word):
                self.assertIn(word, step)


class PluginVersionTests(unittest.TestCase):
    """The plugin's version (step S6 contract 11)."""

    def test_version_is_at_least_0_26_0(self):
        """Step S6 raises the minor version to 0.26.0; a later step raises it further."""
        version = json.loads(read(PLUGIN_JSON))["version"]
        match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
        self.assertIsNotNone(match, version)
        self.assertEqual(int(match.group(1)), 0, version)
        self.assertGreaterEqual(int(match.group(2)), 26, version)


if __name__ == "__main__":
    unittest.main()
