"""Tests for R20: no template markers or guidance left (design 6.7; step S6 contract 4)."""

import unittest

from helpers import (
    ZH_BODY, CheckTestCase, doc_pair, make_config, pr_body, pr_sandbox, run_pr,
)

TITLE = "[docs] Update notes"

# (text, is_marker). One document holds all of them so one run covers every case.
CASES = [
    ("Feature: {{feature-id}}", True),
    ("Many: {{feature-ids, or None}}", True),
    ("Spaces inside {{x y}} are fine", True),
    ("$ {{x}} with a space after the dollar", True),
    ("<!-- template: write the why -->", True),
    ("<!--template: tight-->", True),
    ("<!--   template: loose -->", True),
    ("Mixed ${{ github.sha }} and {{real}}", True),
    ("run: echo ${{ github.sha }}", False),
    ("Hello {{ count }}", False),
    ("Hello {{ count}}", False),
    ("Hello {{count }}", False),
    ("int a[2][2] = {{1, 2}, {3, 4}};", False),
    ("${{x}}", False),
    ("<!-- an ordinary comment -->", False),
    ("<!-- see template: elsewhere -->", False),
    ("<!-- templates are handy -->", False),
    ("{{opened here", False),
    ("and closed there}}", False),
    ("```text", False),
    ("Inside code {{code-marker}}", True),
    ("Inside code {{ spaced }}", False),
    ("```", False),
]


def cases_document():
    """Builds the text of the case document and the lines expected to fail."""
    head = ["# Cases", ""]
    text = "\n".join(head + [t for t, _ in CASES]) + "\n"
    expected = [len(head) + i + 1 for i, (_, bad) in enumerate(CASES) if bad]
    return text, expected


class MarkerScanTests(CheckTestCase):
    """Scans changed documents."""

    def test_markers_and_guidance_fail_with_path_and_line(self):
        """Each marker or guidance comment fails with its path and line."""
        text, expected = cases_document()
        out = run_pr(TITLE, {"docs/cases.md": text})
        self.assert_rule(out, "R20", "fail")
        self.assert_exit(out, 1)
        self.assertEqual(sorted({d["line"] for d in out.details("R20")}), expected, out.describe())
        self.assert_paths(out, "R20", ["docs/cases.md"])

    def test_clean_document_passes(self):
        """A document without markers passes."""
        out = run_pr(TITLE, {"docs/a.md": "# A\n\nText ${{ github.sha }}\n"})
        self.assert_rule(out, "R20", "pass")
        self.assert_clean(out)

    def test_marker_in_chinese_mirror_reports_its_path(self):
        """A marker in a mirror fails with the mirror's path."""
        pair = doc_pair(name="x", version="0.1", zh_body=ZH_BODY + "\n{{todo}}\n")
        out = run_pr(TITLE, pair)
        self.assert_rule(out, "R12", "pass")
        self.assert_rule(out, "R20", "fail")
        self.assert_paths(out, "R20", ["docs/x.zh-CN.md"])

    def test_github_and_troy_mode_folders_are_not_scanned(self):
        """Markers in .github/ and .troy-mode/ are ignored, others are not."""
        changes = {
            ".github/pull_request_template.md": "{{summary}}\n<!-- template: x -->\n",
            ".troy-mode/templates/adr.md": "{{adr-id}}\n",
            "docs/guide.md": "a\nb\n{{todo}}\n",
        }
        out = run_pr("[rules] Update", changes)
        self.assert_rule(out, "R20", "fail")
        self.assert_paths(out, "R20", ["docs/guide.md"])

    def test_github_and_troy_mode_folders_alone_pass(self):
        """A PR that only touches the exempt folders passes R20."""
        changes = {".github/pull_request_template.md": "{{summary}}\n",
                   ".troy-mode/templates/adr.md": "{{adr-id}}\n"}
        self.assert_rule(run_pr("[rules] Update", changes), "R20", "pass")

    def test_allow_markers_exempts_listed_documents(self):
        """A document in allow_markers is not scanned, other documents are."""
        config = make_config(paths={"allow_markers": ["docs/tpl.md"]})
        changes = {"docs/tpl.md": "{{kept}}\n", "docs/other.md": "{{found}}\n"}
        out = run_pr(TITLE, changes, config=config)
        self.assert_rule(out, "R20", "fail")
        self.assert_paths(out, "R20", ["docs/other.md"])

    def test_unchanged_document_with_marker_is_not_scanned(self):
        """Only changed documents are scanned."""
        out = run_pr(TITLE, {"docs/new.md": "clean\n"}, base_files={"docs/old.md": "{{x}}\n"})
        self.assert_rule(out, "R20", "pass")

    def test_deleted_document_with_marker_passes(self):
        """Deleting a document that holds a marker is fine."""
        out = run_pr(TITLE, {"docs/old.md": None}, base_files={"docs/old.md": "{{x}}\n"})
        self.assert_rule(out, "R20", "pass")


class DescriptionTests(CheckTestCase):
    """Scans the PR description."""

    @classmethod
    def setUpClass(cls):
        """Builds one clean PR shared by all description cases."""
        cls.sb = pr_sandbox({"docs/a.md": "a\n"})
        cls.addClassCleanup(cls.sb.close)

    def test_marker_in_description_fails_with_line(self):
        """A marker in the description fails and gives its line number."""
        body = "## Why\n\nBecause.\n\nSee {{issue-id}}\n"
        out = self.sb.check_pr(TITLE, body=body)
        self.assert_rule(out, "R20", "fail")
        self.assertEqual([d["line"] for d in out.details("R20")], [5], out.describe())

    def test_guidance_comment_in_description_fails(self):
        """A template guidance comment in the description fails."""
        body = pr_body() + "\n<!-- template: explain why -->\n"
        self.assert_rule(self.sb.check_pr(TITLE, body=body), "R20", "fail")

    def test_marker_in_description_code_block_fails(self):
        """Code blocks in the description are scanned too."""
        body = pr_body() + "\n```\n{{marker}}\n```\n"
        self.assert_rule(self.sb.check_pr(TITLE, body=body), "R20", "fail")

    def test_clean_description_passes(self):
        """A description with lookalikes but no marker passes."""
        body = pr_body() + "\nRun `${{ github.sha }}` and {{ count }}.\n"
        out = self.sb.check_pr(TITLE, body=body)
        self.assert_rule(out, "R20", "pass")

    def test_no_body_file_skips_the_description(self):
        """Without --body-file the description is not scanned."""
        out = self.sb.check_pr(TITLE)
        self.assert_rule(out, "R20", "pass")


# Step S6 contract 4 (tstack #148, R27): lines a patch may hold that look like template
# leftovers, such as a C++ initializer, a test's expected text, or a changed template.
PATCH_LEFTOVERS = (
    "diff --git a/src/grid.cc b/src/grid.cc\n"
    "--- a/src/grid.cc\n"
    "+++ b/src/grid.cc\n"
    "@@ -1,3 +1,3 @@\n"
    "-int grid[1][2] = {{0, 0}};\n"
    "+int grid[1][2] = {{1, 2}};\n"
    " // {{x}}\n"
    "+// <!-- template: kept -->\n"
)


def model_fix_body(patch: str = PATCH_LEFTOVERS, note: str = "",
                   after: str = "## Soft-limit reason\n\nNone\n") -> str:
    """A description whose ``## Model fix`` section holds one ```diff block.

    Args:
        patch: The block's text, ending with a line feed.
        note: Text of the section before the block.
        after: Sections after ``## Model fix``.

    Returns:
        The description: the fence is line 11, its patch lines 12 to 19, and the leftovers
        lines 16 to 19.
    """
    return ("## Why\n\nB12 crashes.\n\n## What\n\nA test.\n\n## Model fix\n\n" + note
            + "```diff\n" + patch + "```\n\n" + after)


def r20_lines(outcome) -> list:
    """The description line numbers of R20's details, sorted."""
    return sorted(d["line"] for d in outcome.details("R20"))


class ModelFixBlockTests(CheckTestCase):
    """R20 skips the ```diff blocks of the ``## Model fix`` section (step S6 contract 4).

    Written from the step S6 contract (contract 4), tstack issue #148 ("R20 skips the patch
    block"), and the plan after v0.2 (section 4.6) before the code exists. The description is
    scanned without the lines of each ```diff block of its ``## Model fix`` section, fences
    included; everything else is scanned as before, and what is still found keeps the
    description's own line numbers. On ``origin/main`` (``b498ad4``)
    ``test_patch_block_is_not_scanned``, ``test_line_numbers_stay_the_descriptions``,
    ``test_section_text_outside_the_block_is_scanned``, and ``test_every_block_of_the_section_
    is_skipped`` fail, because R20 reads the block; the other tests pass there by design,
    because they check what R20 does today.
    """

    @classmethod
    def setUpClass(cls):
        """Builds one clean PR shared by all cases."""
        cls.sb = pr_sandbox({"docs/a.md": "a\n"})
        cls.addClassCleanup(cls.sb.close)

    def test_patch_block_is_not_scanned(self):
        """``{{1, 2}}``, ``{{x}}``, and ``<!-- template:`` inside the block are not reported."""
        out = self.sb.check_pr(TITLE, body=model_fix_body())
        self.assert_rule(out, "R20", "pass")

    def test_same_text_in_what_is_reported(self):
        """The same lines in ``## What``, outside any block or in a ```diff block there, are
        reported, each at its line."""
        plain = "## Why\n\nx\n\n## What\n\n" + PATCH_LEFTOVERS + "\n## Checks\n\nRan.\n"
        fenced = "## Why\n\nx\n\n## What\n\n```diff\n" + PATCH_LEFTOVERS + "```\n"
        for name, body, first in (("plain", plain, 7), ("a diff block", fenced, 8)):
            with self.subTest(case=name):
                out = self.sb.check_pr(TITLE, body=body)
                self.assert_rule(out, "R20", "fail")
                self.assertEqual(r20_lines(out), [first + 4, first + 5, first + 6, first + 7],
                                 out.describe())

    def test_line_numbers_stay_the_descriptions(self):
        """A marker after the block is reported at its line in the whole description."""
        body = model_fix_body(after="## Soft-limit reason\n\n{{reason}}\n")
        out = self.sb.check_pr(TITLE, body=body)
        self.assert_rule(out, "R20", "fail")
        # Lines 1-10 before the fence, 11 the fence, 12-19 the patch, 20 the closing fence,
        # 21 blank, 22 the heading, 23 blank, 24 the marker.
        self.assertEqual(r20_lines(out), [24], out.describe())

    def test_section_text_outside_the_block_is_scanned(self):
        """A marker in the section's own text, before the block, is reported, and the block's
        lines are not."""
        body = model_fix_body(note="See {{issue-id}}.\n\n")
        out = self.sb.check_pr(TITLE, body=body)
        self.assert_rule(out, "R20", "fail")
        self.assertEqual(r20_lines(out), [11], out.describe())

    def test_every_block_of_the_section_is_skipped(self):
        """Two ```diff blocks in the section: neither is reported."""
        body = model_fix_body(after="```diff\n" + PATCH_LEFTOVERS + "```\n\n## Soft-limit "
                                    "reason\n\nNone\n")
        self.assert_rule(self.sb.check_pr(TITLE, body=body), "R20", "pass")

    def test_changed_documents_are_scanned_as_before(self):
        """A changed document with a ``## Model fix`` section and a ```diff block is scanned
        whole: the skip is the description's only."""
        out = run_pr(TITLE, {"docs/notes.md": model_fix_body()})
        self.assert_rule(out, "R20", "fail")
        self.assert_paths(out, "R20", ["docs/notes.md"])
        self.assertEqual(r20_lines(out), [16, 17, 18, 19], out.describe())


if __name__ == "__main__":
    unittest.main()
