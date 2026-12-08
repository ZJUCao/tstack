"""Text tests of the files step S8 changes besides the code (step S8 contract 8).

Written from the step S8 contract (section 8), the plan after v0.2 (section 4.8, the S8 row of
section 5.2, P1's R29 row, P8's F08 and F15 clauses), and tstack issue #150 (R29's EN and ZH
text) before the change. Text checks use only the exact strings the contract gives; for free
prose they check only the key phrases it names:

- ``troy-mode/templates/rules.md`` and ``rules.zh-CN.md`` gain R29's row between R28 and R30, so
  their R rows are R01 to R31 with no gap; the template comment says "Rules R01 to R31 come from
  troy-mode." with no exception, and the seed row "Seeded with R01 to R31 from troy-mode." (the
  Chinese words in the mirror) (contract 8.1).
- ``docs/troy-mode/requirements.md`` section 6 and its mirror gain the same R29 row; the
  requirements become version 1.87, with a change-log row and the header's sentence (8.1).
- ``version-test-plan.md`` and its mirror: the acceptance record's template comment names the
  ``Accepted as v0.2.0; not run: ...`` form, the ``Device test of v0.2.0: ran ...`` row,
  ``accept-version``, and R29; the table stays as it was (8.2).
- ``product-manager.md``: PM4 no longer says "set each of its features to"; its step 2 names
  ``release.not_run``, ``accept-version``, "Usable on Troy's devices", and R29; the W4 row names
  R29 (8.3).
- ``SKILL.md``, "Version release": step 6 names the ``Not run:`` line, ``release.unticked``,
  ``incomplete``, and R29; step 7 the new ``accept-version`` command line and
  ``release.not_run``; a new part "### Later device test (R29)" with its command, key, PR, branch,
  and closing heading (8.3).
- The guide: ``06-rules`` and ``README`` say "R01 to R31" ("R01 到 R31"); ``07-taking-part`` names
  "Usable on Troy's devices" and R29; ``05-release`` names the later device test;
  ``08-reference``'s heading 8.7, its R29 row (Process, 流程), its PR row, and the two headings
  (8.3).
- Designs F08 at least 1.14 and F15 at least 1.9, mirrors equal; the plugin at least 0.28.0 (8.3).
- Not changed: ``device-test-issue.md``, ``progress.md``, ``progress-issue.md``, every agent file,
  and ``common.md``, compared with ``origin/main`` at ``098d959`` (8.4).

Slips caught here (the contract's planted bugs are code bugs, caught in the flow tests; these are
the file slips): "R29 missing or with a wrong Type or Enforced by", "a rule text that is not the
issue's", "R29 after R30" (``RulesTemplateTests``, ``RequirementsTests``); "the exception left in
the comment or the seed row" (``RulesTemplateTests.test_comment_and_seed_row``); "the
requirements' version not raised" (``RequirementsTests.test_version_is_at_least_1_87``); "PM4
still setting statuses" (``RoleTests``); "the skill's acceptance without ``--not-run`` or without
the later device test" (``SkillTests``); "a guide page with the old range" (``GuideTests``); "the
templates F15 renders from changed" (``UnchangedTests``). Found by planting and added after it:
"PM4's step 2 still telling PM4 to set the statuses, in words other than 'set each of its
features to'" (``RoleTests.test_pm4_step_2_sets_no_status``), and "Troy's request 'test <tag>
on my devices' not routed to the later device test" (``RoutingTests``; the routing table is
not in the contract's words, see its docstring).

On ``origin/main`` (``098d959``) every test fails, except three that pass there by design
(contract 8.2, 8.4, and 11: what they check must stay as it is):
``PlanTemplateTests.test_table_stays`` and both ``UnchangedTests``.

Run from the repository root:
python -m unittest discover -s troy-mode/dev/tests -p test_s8_files.py -v
"""

import json
import re
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
BASE = "098d959"
TEMPLATES = REPO / "troy-mode" / "templates"
GUIDE = REPO / "docs" / "troy-mode" / "guide"
DESIGN = REPO / "docs" / "troy-mode" / "design"
REQUIREMENTS = {"rules.md": REPO / "docs" / "troy-mode" / "requirements.md",
                "rules.zh-CN.md": REPO / "docs" / "troy-mode" / "requirements.zh-CN.md"}
PRODUCT_MANAGER = REPO / "troy-mode" / "roles" / "product-manager.md"
SKILL = REPO / "skills" / "troy-mode" / "SKILL.md"

# R29's Rule cells, word for word from tstack issue #150 (contract 8.1).
R29_EN = ("Troy can accept a version without running some or all of Troy's device-test "
          "scenarios. The acceptance record then names each scenario not run, and the version's "
          "features keep their status labels, because nobody used the version on Troy's devices "
          "(R13). They become \"Usable on Troy's devices\" only after a later device test passes "
          "every scenario not run.")
R29_ZH = ("Troy 可以不运行部分或全部设备测试场景就验收一个版本。这时验收记录写明每个没运行的场景，"
          "这个版本的功能保留原来的状态标签，因为没有人在 Troy 的设备上用过这个版本（R13）。只有之后的设备"
          "测试让每个没运行的场景都通过，这些功能才变成“在 Troy 的设备上可用”。")
# Per language: R29's (rule, Type, Enforced by) (contract 8.1).
ROWS = {
    "rules.md": (R29_EN, "Process",
                 "troy-mode: `accept-version` records the scenarios not run and sets the statuses"),
    "rules.zh-CN.md": (R29_ZH, "流程", "troy-mode：`accept-version` 记录没有运行的场景，并设置状态"),
}
# Per template: the comment's words, the seed row's text, and step S7's words (contract 8.1).
COMMENTS = {
    "rules.md": ("Rules R01 to R31 come from troy-mode.", "Seeded with R01 to R31 from troy-mode.",
                 ("except R29", "without R29")),
    "rules.zh-CN.md": ("R01 到 R31 来自 troy-mode。", "初始化，包含来自 troy-mode 的 R01 到 R31。",
                       ("R29 除外", "不含 R29")),
}
R_IDS = [f"R{n:02d}" for n in range(1, 32)]
R_ROW = re.compile(r"^\| (R\d{2}) \|")
# The guide's range texts (contract 8.3) and step S7's.
GUIDE_RANGES = {
    "06-rules.md": ("R01 to R31", "R01 to R28, R30, and R31"),
    "06-rules.zh-CN.md": ("R01 到 R31", "R01 到 R28、R30 和 R31"),
    "README.md": ("R01 to R31", "R01 to R28, R30, and R31"),
    "README.zh-CN.md": ("R01 到 R31", "R01 到 R28、R30 和 R31"),
}
REFERENCE = {"08-reference.md": ("## 8.7 Rules R01 to R31", "Process"),
             "08-reference.zh-CN.md": ("## 8.7 规则 R01 到 R31", "流程")}
# The version test plan template's comment words (contract 8.2).
PLAN_WORDS = {
    "version-test-plan.md": ("Accepted as v0.2.0; not run: v0.2-S17, v0.2-S18",
                             "Device test of v0.2.0: ran", "accept-version", "R29"),
    "version-test-plan.zh-CN.md": ("已验收为 v0.2.0；没有运行：v0.2-S17、v0.2-S18",
                                   "v0.2.0 的设备测试：运行了", "accept-version", "R29"),
}
ACCEPT_LINE = ("accept-version --tag <tag> --not-run <IDs>|none --notes-file <file> "
               "--notes-zh-file <file>")
OLD_ACCEPT_LINE = "accept-version --tag <tag> --notes-file <file>`"
# An order to set a status (contract 8.3: PM4's step 2 sets none), unless a negation comes
# before it in its sentence or ``accept-version`` is its subject.
SET_STATUS = re.compile(r"(?i)\bset (the|each|its|every|any|their|them)\b[^.]*?"
                        r"(\bstatus|Usable on Troy's devices)")
NEGATION = re.compile(r"(?i)\b(not|never|no longer|don't|doesn't)\b")
ENGINE_SUBJECT = re.compile(r"(?i)accept-version`?\s+(will\s+|then\s+|also\s+|can\s+)?$")
# Troy's request for a later device test in the skill's routing table (contract 6.1's example).
LATER_REQUEST = re.compile(r"(?i)test (v\d+\.\d+\.\d+|<tag>) on my devices")
# Contract 8.4: files that must not change.
UNCHANGED = ["troy-mode/templates/device-test-issue.md", "troy-mode/templates/progress.md",
             "troy-mode/templates/progress-issue.md", "troy-mode/roles/common.md"]


def read(path: Path) -> str:
    """A file's text with LF line endings, or "" when it is missing."""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n") if path.is_file() else ""


def git_text(rev_path: str) -> str:
    """``git show <rev>:<path>`` with LF line endings; the test fails when git cannot."""
    proc = subprocess.run(["git", "-C", str(REPO), "show", rev_path], capture_output=True,
                          check=False)
    if proc.returncode != 0:
        raise AssertionError(f"git show {rev_path}: {proc.stderr.decode('utf-8', 'replace')}")
    return proc.stdout.decode("utf-8").replace("\r\n", "\n")


def git_names(rev: str, folder: str) -> list:
    """The files of a folder at a commit."""
    proc = subprocess.run(["git", "-C", str(REPO), "ls-tree", "--name-only", f"{rev}:{folder}"],
                          capture_output=True, check=False)
    if proc.returncode != 0:
        raise AssertionError(f"git ls-tree {rev}:{folder}: {proc.stderr!r}")
    return [f"{folder}/{name}" for name in proc.stdout.decode("utf-8").split()]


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


def version_cell(text: str, name: str) -> str:
    """The value of the first ``| <name> | <value> |`` row of a text, or ""."""
    match = re.search(rf"^\| {re.escape(name)} \| ([^|]+?) \|", text, flags=re.M)
    return match.group(1) if match else ""


def as_tuple(version: str) -> tuple:
    """``1.87`` as ``(1, 87)``; ``(0, 0)`` for anything else."""
    match = re.fullmatch(r"(\d+)\.(\d+)", version)
    return (int(match.group(1)), int(match.group(2))) if match else (0, 0)


def paragraph(text: str, start: str, end: str) -> str:
    """The text from the line that starts with ``start`` up to the line that starts with
    ``end``; "" without the start."""
    lines = text.split("\n")
    first = next((i for i, line in enumerate(lines) if line.startswith(start)), None)
    if first is None:
        return ""
    last = next((i for i in range(first + 1, len(lines)) if lines[i].startswith(end)),
                len(lines))
    return "\n".join(lines[first:last])


class RulesTemplateTests(unittest.TestCase):
    """R29's row, the template comment, and the seed row (contract 8.1)."""

    def test_r_rows_are_r01_to_r31_with_no_gap(self):
        """Both templates hold R01 to R31, each once, in order: R29 between R28 and R30."""
        for name in ROWS:
            with self.subTest(template=name):
                self.assertEqual(r_ids(read(TEMPLATES / name)), R_IDS)

    def test_r29_cells(self):
        """R29's row: the issue's rule text, Process (流程), the contract's Enforced by,
        troy-mode, and ``{{init-date}}``."""
        for name, (text, kind, by) in ROWS.items():
            with self.subTest(template=name):
                found = [cells(line) for line in r_lines(read(TEMPLATES / name))
                         if line.startswith("| R29 |")]
                self.assertEqual(found, [["R29", text, kind, by, "troy-mode", "{{init-date}}"]])

    def test_comment_and_seed_row(self):
        """The first template comment says "Rules R01 to R31 come from troy-mode." (R01 到 R31
        来自 troy-mode。); the change log's 1.0 row says "Seeded with R01 to R31 from troy-mode."
        (初始化，包含来自 troy-mode 的 R01 到 R31。); step S7's exception for R29 is gone."""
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
    """R29's row in requirements section 6 and the version 1.87 (contract 8.1)."""

    def test_section_6_holds_r29(self):
        """Section 6 holds R01 to R31, each once, in order; R29's Type and Enforced by are the
        templates', and its Rule cell holds the issue's text."""
        for name, (text, kind, by) in ROWS.items():
            lines = r_lines(section(read(REQUIREMENTS[name]), "## 6."))
            with self.subTest(document=REQUIREMENTS[name].name):
                self.assertEqual([R_ROW.match(line).group(1) for line in lines], R_IDS)
                found = [cells(line) for line in lines if line.startswith("| R29 |")]
                self.assertEqual(len(found), 1, found)
                self.assertEqual(found[0][2:4], [kind, by])
                self.assertIn(text, found[0][1])

    def test_version_is_at_least_1_87(self):
        """Both files' version is at least 1.87 and the same; each has a change-log row for
        1.87, and the header's status, which names every version since 1.4, has a sentence for
        1.87 (``1.87``, ``1.87 版``); the mirror says it was synced from its version."""
        en, zh = read(REQUIREMENTS["rules.md"]), read(REQUIREMENTS["rules.zh-CN.md"])
        version = version_cell(en, "Version")
        self.assertGreaterEqual(as_tuple(version), (1, 87), version)
        self.assertEqual(version_cell(zh, "版本"), version)
        for text, status, words in ((en, "Status", r"(?<![\d.])1\.87(?!\d)"),
                                    (zh, "状态", r"(?<![\d.])1\.87 版")):
            with self.subTest(words=words):
                self.assertTrue(re.search(r"^\| 1\.87 \| \d{4}-\d{2}-\d{2} \|", text, flags=re.M),
                                "no change-log row for 1.87")
                self.assertRegex(version_cell(text, status), words)
        self.assertIn(f"同步自英文版 {version}", zh)


class PlanTemplateTests(unittest.TestCase):
    """The version test plan template's acceptance record (contract 8.2)."""

    def test_comment_names_the_forms_and_r29(self):
        """Section 5's template comment names the not-run form, the device test's row,
        ``accept-version``, and R29, in each language."""
        for name, words in PLAN_WORDS.items():
            with self.subTest(template=name):
                text = section(read(TEMPLATES / name), "## 5.")
                comments = " ".join(re.findall(r"<!-- template:.*?-->", text, flags=re.S))
                self.assertNotEqual(comments, "", f"{name}: no template comment in section 5")
                for word in words:
                    self.assertIn(word, comments)

    def test_table_stays(self):
        """Section 5's table lines are those of ``098d959``."""
        for name in PLAN_WORDS:
            with self.subTest(template=name):
                now = section(read(TEMPLATES / name), "## 5.")
                old = section(git_text(f"{BASE}:troy-mode/templates/{name}"), "## 5.")
                self.assertEqual([line for line in now.split("\n") if line.startswith("|")],
                                 [line for line in old.split("\n") if line.startswith("|")])

    def test_comment_changed(self):
        """Section 5's comment is not ``098d959``'s."""
        for name in PLAN_WORDS:
            with self.subTest(template=name):
                now = section(read(TEMPLATES / name), "## 5.")
                old = section(git_text(f"{BASE}:troy-mode/templates/{name}"), "## 5.")
                self.assertNotEqual(now, old)


class RoleTests(unittest.TestCase):
    """PM4 and W4 in ``product-manager.md`` (contract 8.3)."""

    def test_pm4_no_longer_sets_the_statuses(self):
        """"### PM4 Version" no longer says "set each of its features to"."""
        pm4 = section(read(PRODUCT_MANAGER), "### PM4 Version")
        self.assertNotEqual(pm4, "")
        self.assertNotIn("set each of its features to", pm4)

    def test_pm4_step_2(self):
        """PM4's step 2 names ``release.not_run``, ``accept-version``, "Usable on Troy's
        devices", and R29."""
        pm4 = section(read(PRODUCT_MANAGER), "### PM4 Version")
        step = paragraph(pm4, "2. ", "3. ")
        self.assertNotEqual(step, "", pm4)
        for word in ("release.not_run", "accept-version", "Usable on Troy's devices", "R29"):
            with self.subTest(word=word):
                self.assertIn(word, step)

    def test_pm4_step_2_sets_no_status(self):
        """Found by planting ("Set the statuses yourself" passed the checks above): PM4's step 2
        tells PM4 to set no status (no ``set the|each|its|every ... status`` or ``... Usable on
        Troy's devices`` without a negation before it or ``accept-version`` as its subject),
        and one sentence says that ``accept-version`` sets the statuses."""
        step = paragraph(section(read(PRODUCT_MANAGER), "### PM4 Version"), "2. ", "3. ")
        self.assertNotEqual(step, "", "PM4 has no step 2")
        sentences = re.split(r"(?<=[.!?])\s+", step)
        orders = [sentence for sentence in sentences for match in SET_STATUS.finditer(sentence)
                  if not NEGATION.search(sentence[:match.start()])
                  and not ENGINE_SUBJECT.search(sentence[:match.start()])]
        self.assertEqual(orders, [])
        self.assertTrue(any("accept-version" in sentence and re.search(r"(?i)\bsets\b", sentence)
                            and re.search(r"(?i)\bstatus", sentence) for sentence in sentences),
                        step)

    def test_w4_names_r29(self):
        """The W4 row names R29."""
        rows = [line for line in read(PRODUCT_MANAGER).split("\n") if line.startswith("| W4 |")]
        self.assertEqual(len(rows), 1, rows)
        self.assertIn("R29", rows[0])


class SkillTests(unittest.TestCase):
    """The entry skill's section "Version release" (contract 8.3)."""

    @classmethod
    def setUpClass(cls):
        """Reads the section once."""
        cls.release = section(read(SKILL), "## Version release")

    def test_step_6(self):
        """Step 6 names the accepted comment's ``Not run:`` line, ``release.unticked``,
        ``incomplete``, and R29."""
        step = paragraph(self.release, "**6. ", "**7. ")
        self.assertNotEqual(step, "", "no step 6")
        for word in ("Not run:", "release.unticked", "incomplete", "R29"):
            with self.subTest(word=word):
                self.assertIn(word, step)

    def test_step_7(self):
        """Step 7 holds the new command line with ``release.not_run``; the old one is gone."""
        step = paragraph(self.release, "**7. ", "### ")
        self.assertNotEqual(step, "", "no step 7")
        self.assertIn(ACCEPT_LINE, step)
        self.assertIn("release.not_run", step)
        self.assertNotIn(OLD_ACCEPT_LINE, read(SKILL))

    def test_later_device_test_part(self):
        """"### Later device test (R29)" in "Version release" names ``issues
        --later-device-test <tag>``, ``issues.device_test.later``, ``ticked``, ``--device-test
        --ran``, the PR title and branch, and ``Device test recorded``."""
        part = section(self.release, "### Later device test (R29)")
        self.assertNotEqual(part, "", "no part ### Later device test (R29)")
        for word in ("issues --later-device-test <tag>", "issues.device_test.later", "ticked",
                     "--device-test --ran", "[docs] Record the device test of <tag>",
                     "troy-mode/device-test-<tag>", "Device test recorded"):
            with self.subTest(word=word):
                self.assertIn(word, part)


class RoutingTests(unittest.TestCase):
    """The skill's "## Routing" table sends Troy's request to the later device test.

    Not in the contract's words: contract 8.3 names "Troy's request" in the new part, contract
    6.1 gives its example ("test v0.2.0 on my devices"), and the routing table is how the skill
    finds that part."""

    def test_request_routes_to_the_later_device_test(self):
        """Found by planting (no test read the table): one row of the table has Troy's request
        ``test <tag> on my devices`` (or with a real tag, such as ``test v0.1.0 on my devices``)
        among its examples, and its Flow cell names the part "Later device test"."""
        routing = section(read(SKILL), "## Routing")
        self.assertNotEqual(routing, "", "the skill has no section ## Routing")
        rows = [row for row in table_rows(routing) if len(row) >= 2]
        found = [row for row in rows if LATER_REQUEST.search(row[0])]
        self.assertEqual(len(found), 1, rows)
        self.assertRegex(found[0][1], r"(?i)later device test")


class GuideTests(unittest.TestCase):
    """The guide's pages (contract 8.3)."""

    def test_pages_name_the_new_range(self):
        """``06-rules`` and ``README`` say "R01 to R31" ("R01 到 R31"), and no longer step S7's
        "R01 to R28, R30, and R31" ("R01 到 R28、R30 和 R31")."""
        for name, (new, old) in GUIDE_RANGES.items():
            with self.subTest(page=name):
                text = read(GUIDE / name)
                self.assertNotEqual(text, "", f"{name} is missing")
                self.assertIn(new, text)
                self.assertNotIn(old, text)

    def test_reference_heading_and_r29_row(self):
        """8.7's heading is "## 8.7 Rules R01 to R31" ("## 8.7 规则 R01 到 R31"); its table lists
        R01 to R31 in order, and R29's type is Process (流程)."""
        for name, (heading, kind) in REFERENCE.items():
            with self.subTest(page=name):
                text = read(GUIDE / name)
                headings = [line.rstrip() for line in text.split("\n")
                            if line.startswith("## 8.7 ")]
                self.assertEqual(headings, [heading])
                table = section(text, "## 8.7")
                self.assertEqual(r_ids(table), R_IDS)
                found = [cells(line) for line in r_lines(table) if line.startswith("| R29 |")]
                self.assertEqual(len(found), 1, found)
                self.assertEqual(found[0][-1], kind)

    def test_reference_pr_row(self):
        """8.2's table has a row with ``[docs] Record the device test of v0.1.0`` and
        ``troy-mode/device-test-v0.1.0``, in each language."""
        for name in REFERENCE:
            with self.subTest(page=name):
                rows = table_rows(section(read(GUIDE / name), "## 8.2"))
                found = [row for row in rows
                         if any("[docs] Record the device test of v0.1.0" in c for c in row)
                         and any("troy-mode/device-test-v0.1.0" in c for c in row)]
                self.assertEqual(len(found), 1, rows)

    def test_reference_headings(self):
        """8.3 names ``Device test closed:`` and ``Device test recorded:``, in each language."""
        for name in REFERENCE:
            with self.subTest(page=name):
                text = section(read(GUIDE / name), "## 8.3")
                for heading in ("Device test closed:", "Device test recorded:"):
                    self.assertIn(heading, text)

    def test_taking_part_names_the_status_and_r29(self):
        """``07-taking-part`` names "Usable on Troy's devices" (在 Troy 的设备上可用) and R29."""
        for name, status in (("07-taking-part.md", "Usable on Troy's devices"),
                             ("07-taking-part.zh-CN.md", "在 Troy 的设备上可用")):
            with self.subTest(page=name):
                text = read(GUIDE / name)
                self.assertIn(status, text)
                self.assertIn("R29", text)

    def test_release_page_names_the_later_device_test(self):
        """``05-release.md`` names the later device test."""
        self.assertRegex(read(GUIDE / "05-release.md"), r"(?i)later device test")


class VersionTests(unittest.TestCase):
    """The designs' and the plugin's versions (contract 8.3)."""

    def test_designs(self):
        """F08 at least 1.14 and F15 at least 1.9, each mirror at the same version."""
        for name, least in (("F08-release", (1, 14)), ("F15-issues", (1, 9))):
            with self.subTest(design=name):
                en = version_cell(read(DESIGN / f"{name}.md"), "Version")
                zh = version_cell(read(DESIGN / f"{name}.zh-CN.md"), "版本")
                self.assertGreaterEqual(as_tuple(en), least, en)
                self.assertEqual(zh, en)

    def test_plugin_version_is_at_least_0_28_0(self):
        """Step S8 raises the plugin's minor version to 28; a later step raises it further."""
        version = json.loads(read(REPO / ".claude-plugin" / "plugin.json"))["version"]
        match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
        self.assertIsNotNone(match, version)
        self.assertEqual(int(match.group(1)), 0, version)
        self.assertGreaterEqual(int(match.group(2)), 28, version)


class UnchangedTests(unittest.TestCase):
    """Contract 8.4: these files are as they were at ``098d959``. Pass there by design."""

    def test_templates_and_common_unchanged(self):
        """``device-test-issue.md``, ``progress.md``, ``progress-issue.md``, and ``common.md``."""
        for rel in UNCHANGED:
            with self.subTest(file=rel):
                self.assertEqual(read(REPO / rel), git_text(f"{BASE}:{rel}"))

    def test_agent_files_unchanged(self):
        """Every file of ``agents/`` at ``098d959`` is unchanged, and no agent file is added."""
        names = git_names(BASE, "agents")
        self.assertNotEqual(names, [])
        self.assertEqual(sorted(f"agents/{p.name}" for p in (REPO / "agents").iterdir()
                                if p.is_file()), sorted(names))
        for rel in names:
            with self.subTest(file=rel):
                self.assertEqual(read(REPO / rel), git_text(f"{BASE}:{rel}"))


if __name__ == "__main__":
    unittest.main()
