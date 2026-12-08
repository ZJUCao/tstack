"""Text tests of the files step S7 changes besides the code (step S7 contract sections 8 and 9).

Written from the step S7 contract (sections 8 and 9), the plan after v0.2 (section 4.7, the S7
row of section 5.2, P1's R28 row and R16 text, and D299), and tstack issue #149 (R28's EN and ZH
text, its Type, and its Enforced by; R16's new Enforced by) before the change:

- ``troy-mode/templates/rules.md`` and ``rules.zh-CN.md`` gain R28's row right after R27 and
  before R30, so their R rows are R01 to R28, R30, and R31; R16's Enforced by names the
  ``[version]`` PR's exception (R28); the template comment says "Rules R01 to R31 come from
  troy-mode, except R29, which a later version adds." and the change log's seed row "Seeded
  with R01 to R31 from troy-mode, without R29.", with the Chinese words in the mirror.
- ``docs/troy-mode/requirements.md`` section 6 and its mirror gain the same R28 row, and R16's
  new Enforced by.
- The templates README's PR kinds (section 6, both languages) list
  ``[version] Raise the version to v0.2.0``; the PR template's kind list has ``[version]``.
- The guide: "R01 to R28, R30, and R31" in ``06-rules`` and ``README`` ("R01 到 R28、R30 和
  R31" in the mirrors), ``08-reference``'s heading 8.7 and its R28 row (Hard, 硬), its PR table's
  ``[version] Raise the version to`` row, and ``05-release``'s steps row for the version PR
  before the version tests row.
- The packs' READMEs name R28 with their version line: ``version`` in ``[project]`` of
  ``pyproject.toml``; ``VERSION`` in ``project()``.
- The C/C++ skeleton ``CMakeLists-project.txt`` says ``project({{project-name}} VERSION 0.1.0
  LANGUAGES C CXX)`` and keeps its other lines; the C/C++ sample's base ``CMakeLists.txt`` says
  ``project(textstats VERSION 0.1.0 LANGUAGES C CXX)``; the Python skeleton keeps
  ``version = "0.1.0"`` in ``[project]`` (contract 8).

Not tested here (contract 9): the skill and ``product-manager.md`` (the engine's tests cover
them), and requirements 5.5 and 7.2 (a later PR).

Slips caught here (the plan's planted bugs for S7 are code bugs, caught in the checks, flow, and
init tests; these are the file slips, plus one of the planted bugs):

- "the skeleton without ``VERSION 0.1.0``" (contract 10): ``SkeletonTests.test_cpp_skeleton_
  line`` and ``SkeletonTests.test_cpp_sample_line``.
- "R28 missing in the ZH template", "R28 with a wrong Type or Enforced by", or "a rule text that
  is not the issue's": ``RulesTemplateTests.test_r28_cells`` and ``RequirementsTests``;
- "R28 after R30" or "R29 filled with a row": ``RulesTemplateTests.test_r_rows_are_r01_to_r28_
  r30_and_r31`` and ``RequirementsTests.test_section_6_holds_r28``;
- "R16's Enforced by left as it was": ``RulesTemplateTests.test_r16_enforced_by`` and
  ``RequirementsTests.test_r16_enforced_by``;
- "the old range left in the comment or the seed row": ``RulesTemplateTests.test_comment_and_
  seed_row``;
- "a guide page still saying R01 to R27, R30, and R31": ``GuideRangeTests``;
- "the guide's release steps without the version PR, or with it after the version tests":
  ``GuideReleaseTests.test_release_steps_put_the_version_pr_before_the_version_tests``;
- "the PR kind missing from the templates README, the PR template, or the guide's PR table":
  ``PrKindTests`` and ``GuideReleaseTests.test_pr_table_has_the_version_pr``;
- "a pack README without R28 or its version line": ``PackReadmeTests``;
- "the plugin version not raised": ``PluginVersionTests.test_version_is_at_least_0_27_0``,
  added after that planted slip survived.

On ``origin/main`` (``fed3d27``) every test fails but one: no file has R28's row, the templates
and the guide still name the old ranges, no file names the ``[version]`` PR, and the skeleton and
the sample have no ``VERSION``. ``SkeletonTests.test_python_skeleton_version`` passes there by
design: contract 8 keeps the Python skeleton's ``version = "0.1.0"`` unchanged.

Step S8 (step S8 contract 8.1 and 9; tstack #150) adds R29 after R28: the R rows become R01 to
R31 with no gap, the comment "Rules R01 to R31 come from troy-mode.", and the seed row "Seeded
with R01 to R31 from troy-mode.", with the Chinese words in the mirror; the guide says "R01 to
R31" ("R01 到 R31") and 8.7's heading "## 8.7 Rules R01 to R31". This module now expects those,
so its tests of the R rows, the comment, section 6, and the guide's ranges fail on
``origin/main`` (``098d959``).

Run from the repository root:
python -m unittest discover -s troy-mode/dev/tests -p test_s7_files.py -v
"""

import json
import re
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
TEMPLATES = REPO / "troy-mode" / "templates"
GUIDE = REPO / "docs" / "troy-mode" / "guide"
LANG = REPO / "troy-mode" / "lang"
REQUIREMENTS = {"rules.md": REPO / "docs" / "troy-mode" / "requirements.md",
                "rules.zh-CN.md": REPO / "docs" / "troy-mode" / "requirements.zh-CN.md"}
PR_TEMPLATE = TEMPLATES / "pull-request.md"
CPP_SKELETON = LANG / "cpp" / "CMakeLists-project.txt"
CPP_SAMPLE = REPO / "troy-mode" / "samples" / "cpp" / "base" / "CMakeLists.txt"
PY_SKELETON = LANG / "python" / "pyproject-project.toml"

# R28's Rule cells, word for word from tstack issue #149 (contract 9).
R28_EN = ("Each release, a patch release too, first raises the project's version to the "
          "release's tag in one PR titled `[version] Raise the version to <tag>`, before the "
          "version tests and the release PR. That PR changes only the version, in every file "
          "that holds it: the language pack's build file and each file in `[version] files` of "
          "`.troy-mode/config.toml`. No other PR changes the version, and a release PR merges "
          "only when each of those files holds its tag's version.")
R28_ZH = ("每次发布（补丁发布也一样）都先用一个标题为 `[version] Raise the version to <tag>` 的 PR "
          "把项目的版本号提高到这次发布的标签，排在版本测试和发布 PR 之前。这个 PR 只改版本号，而且要改遍"
          "存有版本号的每个文件：语言包的构建文件，以及 `.troy-mode/config.toml` 中 `[version] files` "
          "列出的每个文件。其他 PR 都不改版本号；只有这些文件都存有标签对应的版本号时，发布 PR 才能合并。")
# Per language: R28's (rule, Type, Enforced by), and R16's Enforced by (contract 9).
ROWS = {
    "rules.md": (R28_EN, "Hard", "CI; troy-mode's release steps open the `[version]` PR"),
    "rules.zh-CN.md": (R28_ZH, "硬", "CI；troy-mode 的发布步骤会开 `[version]` PR"),
}
R16_BY = {
    "rules.md": ("Architect. CI flags every change to dependency files, except a `[version]` "
                 "PR's change of the version line (R28)."),
    "rules.zh-CN.md": "架构师。CI 会标出所有依赖文件的改动，`[version]` PR 对版本号那一行的改动除外（R28）。",
}
# Per template: the comment's words, the seed row's text, and step S6's and step S7's words
# (contract 9; since step S8, step S8 contract 8.1).
COMMENTS = {
    "rules.md": ("Rules R01 to R31 come from troy-mode.",
                 "Seeded with R01 to R31 from troy-mode.",
                 ("except R28 and R29", "without R28 and R29", "except R29", "without R29")),
    "rules.zh-CN.md": ("R01 到 R31 来自 troy-mode。",
                       "初始化，包含来自 troy-mode 的 R01 到 R31。",
                       ("R28 和 R29 除外", "不含 R28 和 R29", "R29 除外", "不含 R29")),
}
# R01 to R31 since step S8 (step S8 contract 8.1); R01 to R28, R30, and R31 until then.
R_IDS = [f"R{n:02d}" for n in range(1, 32)]
R_ROW = re.compile(r"^\| (R\d{2}) \|")
# Per guide page: the new range text and the old one (contract 9); the new one is step S8's
# (step S8 contract 8.3), "R01 to R28, R30, and R31" until then.
EN_RANGE = ("R01 to R31", "R01 to R27, R30, and R31")
ZH_RANGE = ("R01 到 R31", "R01 到 R27、R30 和 R31")
GUIDE_RANGES = {
    "06-rules.md": EN_RANGE, "06-rules.zh-CN.md": ZH_RANGE,
    "README.md": EN_RANGE, "README.zh-CN.md": ZH_RANGE,
}
REFERENCE_HEADING = "## 8.7 Rules R01 to R31"
VERSION_TITLE = "`[version] Raise the version to v0.2.0`"
CPP_LINE = "project({{project-name}} VERSION 0.1.0 LANGUAGES C CXX)"
SAMPLE_LINE = "project(textstats VERSION 0.1.0 LANGUAGES C CXX)"


def read(path: Path) -> str:
    """A file's text with LF line endings, or "" when it is missing."""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n") if path.is_file() else ""


def cells(line: str) -> list:
    """The cells of a Markdown table row, stripped."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def r_lines(text: str) -> list:
    """The lines of a text that are R rows, in order."""
    return [line for line in text.split("\n") if R_ROW.match(line)]


def r_ids(text: str) -> list:
    """The IDs of a text's R rows, in order."""
    return [R_ROW.match(line).group(1) for line in r_lines(text)]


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


def table_rows(text: str) -> list:
    """The cells of each Markdown table row of a text that is not a header rule."""
    return [cells(line) for line in text.split("\n")
            if line.startswith("|") and not re.match(r"^\|\s*-", line)]


def code_lines(text: str) -> list:
    """The lines of a CMake file that are neither blank nor comments, stripped."""
    return [line.strip() for line in text.split("\n")
            if line.strip() and not line.lstrip().startswith("#")]


class RulesTemplateTests(unittest.TestCase):
    """R28's row, R16's Enforced by, the template comment, and the seed row (contract 9)."""

    def test_r_rows_are_r01_to_r28_r30_and_r31(self):
        """Both templates hold R01 to R31, each once, in order: R28 right after R27 and before
        R29 (until step S8, before R30, with no row for R29)."""
        for name in ROWS:
            with self.subTest(template=name):
                self.assertEqual(r_ids(read(TEMPLATES / name)), R_IDS)

    def test_r28_cells(self):
        """R28's row: the issue's rule text, Hard (硬), "CI; troy-mode's release steps open the
        `[version]` PR" (CI；troy-mode 的发布步骤会开 `[version]` PR), troy-mode, and
        ``{{init-date}}``."""
        for name, (text, kind, by) in ROWS.items():
            with self.subTest(template=name):
                found = [cells(line) for line in r_lines(read(TEMPLATES / name))
                         if line.startswith("| R28 |")]
                self.assertEqual(found, [["R28", text, kind, by, "troy-mode", "{{init-date}}"]])

    def test_r16_enforced_by(self):
        """R16's Enforced by names the ``[version]`` PR's exception and R28; its other cells stay
        (Review, 审查; troy-mode; ``{{init-date}}``)."""
        kinds = {"rules.md": "Review", "rules.zh-CN.md": "审查"}
        for name, by in R16_BY.items():
            with self.subTest(template=name):
                found = [cells(line) for line in r_lines(read(TEMPLATES / name))
                         if line.startswith("| R16 |")]
                self.assertEqual(len(found), 1, found)
                self.assertEqual(found[0][2:], [kinds[name], by, "troy-mode", "{{init-date}}"])

    def test_comment_and_seed_row(self):
        """The first template comment says that R01 to R31 come from troy-mode (except R29 until
        step S8); the change log's 1.0 row says it was seeded with R01 to R31 (without R29 until
        step S8); step S6's words "except R28 and R29" and "without R28 and R29" and step S7's
        "except R29" and "without R29" are gone."""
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
    """R28's row and R16's Enforced by in requirements section 6, both languages (plan P1)."""

    def test_section_6_holds_r28(self):
        """Section 6 holds R01 to R31 (since step S8; R01 to R28, R30, and R31 until then), each
        once; R28's Type and Enforced by are the templates', and its Rule cell holds the issue's
        text."""
        for name, (text, kind, by) in ROWS.items():
            lines = r_lines(section(read(REQUIREMENTS[name]), "## 6."))
            with self.subTest(document=REQUIREMENTS[name].name):
                self.assertEqual([R_ROW.match(line).group(1) for line in lines], R_IDS)
                found = [cells(line) for line in lines if line.startswith("| R28 |")]
                self.assertEqual(len(found), 1, found)
                self.assertEqual(found[0][2:4], [kind, by])
                self.assertIn(text, found[0][1])

    def test_r16_enforced_by(self):
        """R16's Enforced by in section 6 is the templates' new text."""
        for name, by in R16_BY.items():
            lines = r_lines(section(read(REQUIREMENTS[name]), "## 6."))
            with self.subTest(document=REQUIREMENTS[name].name):
                found = [cells(line) for line in lines if line.startswith("| R16 |")]
                self.assertEqual(len(found), 1, found)
                self.assertEqual(found[0][3], by)


class PrKindTests(unittest.TestCase):
    """The ``[version]`` kind in the templates README and the PR template (contract 9)."""

    def test_templates_readme_lists_the_kind(self):
        """Section 6 (PR kinds) of ``README.md`` and its mirror has a row whose title example is
        ``[version] Raise the version to v0.2.0``."""
        for name in ("README.md", "README.zh-CN.md"):
            with self.subTest(readme=name):
                rows = table_rows(section(read(TEMPLATES / name), "## 6."))
                found = [row for row in rows if len(row) > 1 and row[1].startswith(VERSION_TITLE)]
                self.assertEqual(len(found), 1, rows)

    def test_pull_request_template_lists_the_kind(self):
        """The PR template's first comment lists the kinds; one line starts ``  [version]``."""
        comment = re.search(r"<!--.*?-->", read(PR_TEMPLATE), flags=re.S)
        self.assertIsNotNone(comment, "pull-request.md has no template comment")
        lines = [line for line in comment.group(0).split("\n") if line.startswith("  [version]")]
        self.assertEqual(len(lines), 1, comment.group(0))


class GuideRangeTests(unittest.TestCase):
    """The guide's range texts and section 8.7 (contract 9)."""

    def test_pages_name_the_new_range(self):
        """``06-rules`` and ``README`` say "R01 to R31" ("R01 到 R31" in the mirrors; "R01 to R28,
        R30, and R31" until step S8), and no longer "R01 to R27, R30, and R31"."""
        for name, (new, old) in GUIDE_RANGES.items():
            with self.subTest(page=name):
                text = read(GUIDE / name)
                self.assertNotEqual(text, "", f"{name} is missing")
                self.assertIn(new, text)
                self.assertNotIn(old, text)

    def test_reference_heading(self):
        """Section 8.7's heading is "## 8.7 Rules R01 to R31" (with "R01 to R28, R30, and R31"
        until step S8); the mirror's 8.7 heading names "R01 到 R31"."""
        for name, want in (("08-reference.md", EN_RANGE[0]),
                           ("08-reference.zh-CN.md", ZH_RANGE[0])):
            with self.subTest(page=name):
                headings = [line.rstrip() for line in read(GUIDE / name).split("\n")
                            if line.startswith("## 8.7 ")]
                self.assertEqual(len(headings), 1, headings)
                self.assertIn(want, headings[0])
                if name == "08-reference.md":
                    self.assertEqual(headings[0], REFERENCE_HEADING)

    def test_reference_table_lists_r28(self):
        """The table under 8.7 lists R01 to R31 (R01 to R28, R30, and R31 until step S8), each
        once, in order, and R28's type is Hard (硬 in the mirror)."""
        for name, kind in (("08-reference.md", "Hard"), ("08-reference.zh-CN.md", "硬")):
            with self.subTest(page=name):
                text = section(read(GUIDE / name), "## 8.7")
                self.assertEqual(r_ids(text), R_IDS)
                found = [cells(line) for line in r_lines(text) if line.startswith("| R28 |")]
                self.assertEqual(len(found), 1, found)
                self.assertEqual(found[0][-1], kind)


class GuideReleaseTests(unittest.TestCase):
    """The guide's release steps and PR table name the ``[version]`` PR (contract 9)."""

    def test_release_steps_put_the_version_pr_before_the_version_tests(self):
        """``05-release.md``'s steps table (5.3) has a row naming
        ``[version] Raise the version to v0.1.0`` or ``[version]``, before the version tests row
        (the one naming ``[v0.1 tests]``)."""
        rows = table_rows(section(read(GUIDE / "05-release.md"), "## 5.3"))
        joined = [" | ".join(row) for row in rows]
        version = [i for i, row in enumerate(joined) if "[version]" in row]
        tests = [i for i, row in enumerate(joined) if "[v0.1 tests]" in row]
        self.assertNotEqual(version, [], joined)
        self.assertEqual(len(tests), 1, joined)
        self.assertLess(version[0], tests[0], joined)

    def test_pr_table_has_the_version_pr(self):
        """``08-reference.md``'s PR table (8.2) has a row with ``[version] Raise the version
        to``."""
        rows = table_rows(section(read(GUIDE / "08-reference.md"), "## 8.2"))
        found = [row for row in rows if any("[version] Raise the version to" in c for c in row)]
        self.assertNotEqual(found, [], rows)


def r28_units(text: str) -> list:
    """Each place a README names R28: the line itself, and for a heading its whole section."""
    lines = text.split("\n")
    units = []
    for index, line in enumerate(lines):
        if "R28" not in line:
            continue
        if re.match(r"^#+ ", line):
            units.append(line + "\n" + section("\n".join(lines[index:]), line.rstrip()))
        else:
            units.append(line)
    return units


class PackReadmeTests(unittest.TestCase):
    """The packs' READMEs name R28 and their version line (contract 9, English only)."""

    def test_python_readme(self):
        """``lang/python/README.md`` names R28, and where it does, ``version`` in ``[project]``
        of ``pyproject.toml``."""
        units = r28_units(read(LANG / "python" / "README.md"))
        self.assertNotEqual(units, [], "the Python pack's README does not name R28")
        whole = [unit for unit in units
                 if all(word in unit for word in ("version", "[project]", "pyproject.toml"))]
        self.assertNotEqual(whole, [], units)

    def test_cpp_readme(self):
        """``lang/cpp/README.md`` names R28, and where it does, ``VERSION`` in ``project()``."""
        units = r28_units(read(LANG / "cpp" / "README.md"))
        self.assertNotEqual(units, [], "the C/C++ pack's README does not name R28")
        whole = [unit for unit in units if "VERSION" in unit and "project(" in unit]
        self.assertNotEqual(whole, [], units)


class SkeletonTests(unittest.TestCase):
    """The C/C++ skeleton and sample hold ``VERSION 0.1.0``; the Python skeleton is unchanged
    (contract 8)."""

    def test_cpp_skeleton_line(self):
        """``CMakeLists-project.txt``'s lines are the minimum version, ``project({{project-name}}
        VERSION 0.1.0 LANGUAGES C CXX)``, and the include, in that order."""
        self.assertEqual(code_lines(read(CPP_SKELETON)),
                         ["cmake_minimum_required(VERSION 3.28)", CPP_LINE,
                          "include(cmake/troy.cmake)"])

    def test_cpp_sample_line(self):
        """The C/C++ sample's base ``CMakeLists.txt`` holds ``project(textstats VERSION 0.1.0
        LANGUAGES C CXX)`` once and no other ``project(`` line."""
        lines = code_lines(read(CPP_SAMPLE))
        self.assertIn(SAMPLE_LINE, lines)
        self.assertEqual([line for line in lines if line.lower().startswith("project")],
                         [SAMPLE_LINE])

    def test_python_skeleton_version(self):
        """``pyproject-project.toml`` still has ``version = "0.1.0"`` in ``[project]``. Passes on
        ``origin/main`` by design."""
        text = read(PY_SKELETON)
        self.assertEqual(tomllib.loads(text.replace("{{", "").replace("}}", ""))["project"]
                         ["version"], "0.1.0")
        self.assertIn('version = "0.1.0"', text.split("\n"))


class PluginVersionTests(unittest.TestCase):
    """The plugin's version (step S7: the minor version rises to 0.27.0)."""

    def test_version_is_at_least_0_27_0(self):
        """Step S7 raises the minor version to 0.27.0; a later step raises it further."""
        version = json.loads(read(REPO / ".claude-plugin" / "plugin.json"))["version"]
        match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
        self.assertIsNotNone(match, version)
        self.assertEqual(int(match.group(1)), 0, version)
        self.assertGreaterEqual(int(match.group(2)), 27, version)


if __name__ == "__main__":
    unittest.main()
