"""Text tests of the files step S9 changes besides the code (step S9 contract 8).

Written from the step S9 contract (section 8) and F17 design 11 (P3's ``reflect`` row, P5)
before the change. Text checks use only the exact strings the contract gives; for free prose
they check only the key phrases it names:

- ``docs/troy-mode/requirements.md`` and its mirror become version 1.89 at least, with a
  change-log row and the header's status sentence; the 4.1 ``reflect`` row's text is P3's, and
  5.5 item 7 starts with P5's sentence, with R25's sentence after it (8, "Requirements 1.89").
- The guide's page 05, section 5.8, in both languages: ``reflect``, the digest's file
  ``troy-mode/retro/<tag>.md``, and the heading ``Proposals from the sessions``; the English
  page says the digest stays on Troy's PC and is never posted (8, "The guide").
- The plugin at least 0.29.0 (8, "The plugin").
- Not changed, compared with ``origin/main`` at ``fbdacea``: ``reflect``'s skill and its four
  templates (contract 6: the prompts use them unchanged), the rules templates (8, "no new
  rule"), and the guide's page 08 and its mirror (8: it lists no ``retro`` command).

Slips caught here (the contract's planted bugs are code and skill bugs, caught in the flow
tests): planted bug 22's last item, "the guide's page 05 mentions the digest and ``reflect``
while its zh mirror does not" (``GuideTests``); "the requirements' version not raised" and "a
mirror not synced" (``RequirementsTests``); "a template of ``reflect`` edited"
(``UnchangedTests``).

Choice where the contract is open: Markdown links are taken out of a cell or an item before it
is compared, so ``[F17 design](...) D166`` and ``F17 design D166`` both pass.

On ``origin/main`` (``fbdacea``) every test fails, except the three ``UnchangedTests``, which pass
there by design: what they check must stay as it is.

Run from the repository root:
python -m unittest discover -s troy-mode/dev/tests -p test_s9_files.py -v
"""

import json
import re
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
BASE = "fbdacea"
GUIDE = REPO / "docs" / "troy-mode" / "guide"
REQUIREMENTS = REPO / "docs" / "troy-mode" / "requirements.md"
REQUIREMENTS_ZH = REPO / "docs" / "troy-mode" / "requirements.zh-CN.md"
PLUGIN = REPO / ".claude-plugin" / "plugin.json"
# Contract 8: P3's row text and P5's sentence, word for word; R25's sentence stays after P5's.
P3 = ("Reviewing a version's sessions at the retrospective, from a digest of their transcripts, "
      "for lessons that become rules or tstack issues (F17 design D166)")
P5 = ("A retrospective turns problems that repeated during the version into new rules or checks "
      "(5.8), from the version's PRs and, with `reflect`, from its sessions (F17 design D166).")
R25 = ("Before the release test, troy-mode resolves the open follow-ups, and the retrospective "
       "lists them (R25).")
# Contract 8, "The guide": what section 5.8 names in each language.
GUIDE_WORDS = {"05-release.md": ("`reflect`", "troy-mode/retro/<tag>.md",
                                 "Proposals from the sessions"),
               "05-release.zh-CN.md": ("`reflect`", "troy-mode/retro/<tag>.md",
                                       "Proposals from the sessions")}
UNCHANGED = ["skills/reflect/SKILL.md", "skills/reflect/references/judgment-reviewer.md",
             "skills/reflect/references/tooling-reviewer.md",
             "skills/reflect/references/divergent-reviewer.md",
             "skills/reflect/references/synthesizer.md", "troy-mode/templates/rules.md",
             "troy-mode/templates/rules.zh-CN.md", "docs/troy-mode/guide/08-reference.md",
             "docs/troy-mode/guide/08-reference.zh-CN.md"]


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


def unlinked(text: str) -> str:
    """Markdown links ``[text](url)`` made their text."""
    return re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)


def cells(line: str) -> list:
    """The cells of a Markdown table row, stripped."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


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


def version_cell(text: str, name: str) -> str:
    """The value of the first ``| <name> | <value> |`` row of a text, or ""."""
    match = re.search(rf"^\| {re.escape(name)} \| ([^|]+?) \|", text, flags=re.M)
    return match.group(1) if match else ""


def as_tuple(version: str) -> tuple:
    """``1.89`` as ``(1, 89)``, ``0.29.0`` as ``(0, 29, 0)``; ``(0,)`` for anything else."""
    return tuple(int(n) for n in version.split(".")) \
        if re.fullmatch(r"\d+(\.\d+)+", version) else (0,)


def reflect_row(text: str) -> list:
    """The cells of each 4.1 table row whose first cell is ``reflect``."""
    return [cells(line) for line in section(text, "### 4.1").split("\n")
            if line.startswith("| `reflect` |")]


def item_7(text: str) -> list:
    """The lines of section 5.5 that are its item 7."""
    return [line for line in section(text, "### 5.5").split("\n") if line.startswith("7. ")]


class RequirementsTests(unittest.TestCase):
    """Requirements 1.89 and its mirror (contract 8, "Requirements 1.89")."""

    def test_version_is_at_least_1_89(self):
        """Both files' version is at least 1.89 and the same; each has a change-log row for
        1.89, and the header's status has a sentence for 1.89 (``1.89``, ``1.89 版``); the
        mirror says it was synced from its version."""
        en, zh = read(REQUIREMENTS), read(REQUIREMENTS_ZH)
        version = version_cell(en, "Version")
        self.assertGreaterEqual(as_tuple(version), (1, 89), version)
        self.assertEqual(version_cell(zh, "版本"), version)
        for text, status, words in ((en, "Status", r"(?<![\d.])1\.89(?!\d)"),
                                    (zh, "状态", r"(?<![\d.])1\.89 版")):
            with self.subTest(words=words):
                self.assertTrue(re.search(r"^\| 1\.89 \| \d{4}-\d{2}-\d{2} \|", text, flags=re.M),
                                "no change-log row for 1.89")
                self.assertRegex(version_cell(text, status), words)
        self.assertIn(f"同步自英文版 {version}", zh)

    def test_reflect_row_is_p3s_text(self):
        """The 4.1 ``reflect`` row is ``| `reflect` | <P3's text> |``, once."""
        rows = [[unlinked(cell) for cell in row] for row in reflect_row(read(REQUIREMENTS))]
        self.assertEqual(rows, [["`reflect`", P3]])

    def test_item_7_starts_with_p5(self):
        """5.5 item 7 is P5's sentence, then R25's, still numbered 7."""
        self.assertEqual([unlinked(line) for line in item_7(read(REQUIREMENTS))],
                         [f"7. {P5} {R25}"])

    def test_mirror_names_d166(self):
        """The mirror's ``reflect`` row names D166 and no longer says the retrospective does not
        call it; its item 7 names ``reflect``, D166, and R25."""
        rows = reflect_row(read(REQUIREMENTS_ZH))
        self.assertEqual(len(rows), 1, rows)
        self.assertIn("D166", rows[0][1])
        self.assertNotIn("复盘还没有调用它", rows[0][1])
        items = item_7(read(REQUIREMENTS_ZH))
        self.assertEqual(len(items), 1, items)
        for words in ("`reflect`", "D166", "R25"):
            self.assertIn(words, items[0])


class GuideTests(unittest.TestCase):
    """The guide's page 05, section 5.8, in both languages (contract 8, "The guide")."""

    def test_section_5_8_names_the_digest_and_reflect(self):
        """Planted bug 22 "page 05 mentions the digest and ``reflect`` while its zh mirror does
        not": each page's 5.8 names ``reflect``, ``troy-mode/retro/<tag>.md``, and
        ``Proposals from the sessions``."""
        for name, words in GUIDE_WORDS.items():
            text = section(read(GUIDE / name), "## 5.8")
            with self.subTest(page=name):
                self.assertTrue(text.strip(), f"{name}: no section 5.8")
                for word in words:
                    self.assertIn(word, text)

    def test_english_says_never_posted(self):
        """The English 5.8 says the digest stays on Troy's PC and is never posted."""
        text = section(read(GUIDE / "05-release.md"), "## 5.8")
        self.assertRegex(text, r"(?i)\bnever posted\b")
        self.assertRegex(text, r"\bPC\b")


class PluginTests(unittest.TestCase):
    """The plugin's version (contract 8, "The plugin")."""

    def test_version_is_at_least_0_29_0(self):
        """``.claude-plugin/plugin.json`` is at least 0.29.0."""
        version = str(json.loads(read(PLUGIN) or "{}").get("version", ""))
        self.assertGreaterEqual(as_tuple(version), (0, 29, 0), version)


class UnchangedTests(unittest.TestCase):
    """Files the step must not change, against ``fbdacea``. These pass there by design."""

    def test_reflect_and_its_templates(self):
        """``skills/reflect/SKILL.md`` and its four templates are those of ``fbdacea``: the
        retrospective fills their marks in the prompt, never in the files (contract 6)."""
        for rel in UNCHANGED[:5]:
            with self.subTest(path=rel):
                self.assertEqual(read(REPO / rel), git_text(f"{BASE}:{rel}"))

    def test_rules_templates(self):
        """The rules templates are those of ``fbdacea``: no new rule (contract 8)."""
        for rel in UNCHANGED[5:7]:
            with self.subTest(path=rel):
                self.assertEqual(read(REPO / rel), git_text(f"{BASE}:{rel}"))

    def test_guide_page_08(self):
        """The guide's page 08 and its mirror are those of ``fbdacea``: it lists no ``retro``
        command (contract 8)."""
        for rel in UNCHANGED[7:]:
            with self.subTest(path=rel):
                self.assertEqual(read(REPO / rel), git_text(f"{BASE}:{rel}"))


if __name__ == "__main__":
    unittest.main()
