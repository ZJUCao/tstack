"""status for an acceptance without some scenarios (R29; step S8 contract 5.2 to 5.5).

Written from the step S8 contract, tstack issue #150, and the plan after v0.2 (section 4.8)
before the code. The release fixtures are ``issues_helpers``': v0.1 (F01, F02) accepted and
tested, release PR #30 open, Troy's scenarios v0.1-S02, v0.1-S04, and v0.1-S05.

Covered:

- Step S8 contract 5.2: ``release.not_run`` from the newest ``Release test by Troy, run <n>:
  accepted`` comment's ``Not run:`` line (the IDs once each in line order, [] for ``none`` in any
  case), null without an accepted comment, without the line, or when the line names no ID;
  failed and not-accepted comments never read (``NotRunCommentTests``).
- Step S8 contract 5.3: ``release.unticked`` from the open checklist of ``release.tag``, the
  unticked scenario boxes in body order, [] when all are ticked, null without a checklist, for
  another tag's checklist, or when the issues are not read (``UntickedTests``).
- Step S8 contract 5.4: the ``accept`` step's text (``AcceptStepTests``).
- Step S8 contract 5.5: the progress file's ``- Not run on Troy's devices:`` line right after
  ``Follow-ups``, several versions joined with ``; ``, absent with nothing unrun, and its change
  makes the file out of date (``ProgressLineTests``); with the not-run lists unchanged the file
  stays current, so the line reads back as it was written (``ProgressCurrentTests``).

Planted bugs of step S8 contract 10 caught here:

- (9) ``release.not_run`` read from the oldest accepted comment, or from a failed one:
  ``NotRunCommentTests.test_newest_accepted_comment_counts`` and
  ``test_failed_and_not_accepted_comments_are_never_read``.
- (10) ``release.unticked`` from another tag's checklist, or listing ticked boxes:
  ``UntickedTests.test_another_tags_checklist_gives_null`` and
  ``test_unticked_boxes_in_body_order``.
- (11) the progress line shown with nothing unrun, or missing with something unrun:
  ``ProgressLineTests.test_line_absent_with_nothing_unrun`` and
  ``test_line_right_after_follow_ups``.
- Found by planting, added after it: the line not read back from the file (dropped or changed
  when the file is parsed), so a ``status`` with nothing changed rebuilds the file:
  ``ProgressCurrentTests.test_unchanged_line_keeps_the_file_current`` and
  ``test_second_write_progress_does_not_rebuild``.

On ``origin/main`` (``098d959``) every test fails, since ``release`` has neither ``not_run`` nor
``unticked``, the step text is the old one, and the progress file has no such line (both
``ProgressCurrentTests`` first check that the written file has it), but one:
``ProgressLineTests.test_line_absent_with_nothing_unrun`` passes there by design (today's file
has the template's nine fields; contract 5.5 keeps that when nothing is unrun).

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p test_not_run_status.py -v
"""

import re
import unittest
from dataclasses import replace

from flow_helpers import (
    F01, F02, F03, PROGRESS, PROGRESS_FIELDS, FlowCase, Project, base_step, fake_status_runs,
    parallel, release_step, stages, version_plan_files, version_tests_step,
)
from issues_helpers import (
    COMMIT1, COMMIT2, RELEASE_FEATURES, TAG, checklist_issue, passed, patch_fakes,
    patched_steps, project_files, release_fakes, release_steps, status_run, waiting,
)
from not_run_helpers import NOT_RUN1, released, v01_plan

BAD_GATEWAY = "HTTP 502: Bad Gateway (https://api.github.com/graphql)"
D1, D2 = "2026-11-29", "2026-12-02"
STEP_TEXT = ("Release v0.1.0: Troy accepted. PM4 dates the changelog section, then run "
             "accept-version with --not-run from release.not_run, and merge PR #30.")
OLD_STEP = "Set the statuses (PM4)"
LINE = "- Not run on Troy's devices: "


def accepted(line=None, run: int = 1, result: str = "accepted") -> str:
    """Troy's record on the release PR, with the ``Not run:`` line second when given."""
    head = f"Release test by Troy, run {run}: {result}"
    return head + (f"\n{line}" if line is not None else "") + "\n\nTroy: fine on my laptop."


RUN1 = (passed(1, COMMIT1), waiting())
RUN2 = (passed(2, COMMIT2), waiting())
COMMENT_CASES = {
    "ids": ([*RUN1, accepted("Not run: v0.1-S04, v0.1-S05")], ["v0.1-S04", "v0.1-S05"]),
    "each once, in line order": ([*RUN1, accepted("Not run: v0.1-S05, v0.1-S02, v0.1-S05")],
                                 ["v0.1-S05", "v0.1-S02"]),
    "none": ([*RUN1, accepted("Not run: none")], []),
    "NONE": ([*RUN1, accepted("Not run: NONE")], []),
    "old comment": ([*RUN1, accepted()], None),
    "no ID": ([*RUN1, accepted("Not run: later")], None),
    "no accepted comment": ([*RUN1], None),
    "newest is none": ([*RUN1, accepted("Not run: v0.1-S02"), *RUN2,
                        accepted("Not run: none", run=2)], []),
    "newest names one": ([*RUN1, accepted("Not run: none"), *RUN2,
                          accepted("Not run: v0.1-S05", run=2)], ["v0.1-S05"]),
    "failed after accepted": ([*RUN1, accepted("Not run: v0.1-S04"),
                               accepted("Not run: v0.1-S02", result="failed")], ["v0.1-S04"]),
    "failed only": ([*RUN1, accepted("Not run: v0.1-S05", result="failed")], None),
    "not accepted only": ([*RUN1, accepted("Not run: v0.1-S05", result="not accepted")], None),
}


def checklist_body(boxes, tag: str = TAG) -> str:
    """A device-test checklist body with the scenario boxes given as ``(ID, name, ticked)``
    and the accept box last, ticked when every scenario box is."""
    lines = [f"<!-- troy-mode: device-test {tag} -->",
             f"**在你的设备上测试 {tag}** · 第 1 轮 · 要测的提交：34a7728", ""]
    for sid, name, ticked in boxes:
        lines += [f"- [{'x' if ticked else ' '}] **{sid} {name}**", "  步骤：运行 wc", "  预期：显示统计结果"]
    every = all(ticked for _, _, ticked in boxes)
    lines += [f"- [{'x' if every else ' '}] **我接受 {tag}。**", "",
              "<details><summary>English</summary>", "", f"**Test {tag} on your devices**", "",
              "</details>", ""]
    return "\n".join(lines)


SOME = checklist_body([("v0.1-S05", "PT02", False), ("v0.1-S02", "在 Troy 的笔记本上统计", True),
                       ("v0.1-S04", "在 Windows Terminal 里读中文", False)])
ALL = checklist_body([("v0.1-S02", "在 Troy 的笔记本上统计", True),
                      ("v0.1-S04", "在 Windows Terminal 里读中文", True),
                      ("v0.1-S05", "PT02", True)])


class NotRunCommentTests(FlowCase):
    """Step S8 contract 5.2: ``release.not_run``."""

    @classmethod
    def setUpClass(cls):
        """Runs status on one clone per case, side by side."""
        cls.outs = fake_status_runs({name: (release_steps(), release_fakes(*bodies))
                                     for name, (bodies, _) in COMMENT_CASES.items()})

    def not_run(self, name: str):
        """A case's ``release.not_run``; the release must be v0.1.0's on PR #30."""
        report = self.report_of(self.outs[name][0], 0, "status")
        release = report["release"]
        self.assertEqual((release["tag"], release["pr"]), (TAG, 30))
        self.assertIn("not_run", release)
        return release["not_run"]

    def check(self, *names: str) -> None:
        """Each case gives its expected value."""
        for name in names:
            with self.subTest(case=name):
                self.assertEqual(self.not_run(name), COMMENT_CASES[name][1])

    def test_ids_from_the_not_run_line(self):
        """``Not run: v0.1-S04, v0.1-S05`` gives those IDs, each once, in the line's order."""
        self.check("ids", "each once, in line order")

    def test_none_in_any_case_is_empty(self):
        """``Not run: none`` and ``Not run: NONE``: []."""
        self.check("none", "NONE")

    def test_null_without_a_line_or_an_id(self):
        """An old accepted comment without the line, a line naming no ID, and no accepted
        comment at all: null."""
        self.check("old comment", "no ID", "no accepted comment")

    def test_newest_accepted_comment_counts(self):
        """Planted bug 9 (the oldest): of two accepted comments, the newer decides, either
        way round."""
        self.check("newest is none", "newest names one")

    def test_failed_and_not_accepted_comments_are_never_read(self):
        """Planted bug 9 (a failed one): a failed comment's ``Not run:`` line is not read, after
        an accepted comment or alone; nor a not-accepted one's."""
        self.check("failed after accepted", "failed only", "not accepted only")


class UntickedTests(FlowCase):
    """Step S8 contract 5.3: ``release.unticked``."""

    @classmethod
    def setUpClass(cls):
        """Runs status on one clone per case, side by side."""
        issue_list = (["issue", "list", "--state", "all"], BAD_GATEWAY)
        cls.outs = fake_status_runs({
            "some unticked": (release_steps(), release_fakes(*RUN1, all_issues=[
                checklist_issue(9, TAG, SOME)])),
            "every one ticked": (release_steps(), release_fakes(*RUN1, all_issues=[
                checklist_issue(9, TAG, ALL)])),
            "no checklist": (release_steps(), release_fakes(*RUN1)),
            "issues not read": (release_steps(), release_fakes(*RUN1, all_issues=[
                checklist_issue(9, TAG, SOME)], fail_on=[issue_list])),
            "another tag's checklist": (patched_steps(), patch_fakes(
                passed(1, COMMIT1), waiting("v0.1.1"), all_issues=[checklist_issue(9, TAG, SOME)])),
        })

    def release(self, name: str) -> dict:
        """A case's ``release``, which must have the ``unticked`` key."""
        report = self.report_of(self.outs[name][0], 0, "status")
        self.assertIn("unticked", report["release"])
        return report["release"]

    def test_unticked_boxes_in_body_order(self):
        """Planted bug 10 (ticked boxes listed): v0.1-S05 and v0.1-S04 unticked, in the body's
        order, v0.1-S02 ticked and left out."""
        self.assertEqual(self.release("some unticked")["unticked"], ["v0.1-S05", "v0.1-S04"])

    def test_every_box_ticked_is_empty(self):
        """Every scenario box ticked: []."""
        self.assertEqual(self.release("every one ticked")["unticked"], [])

    def test_null_without_a_checklist_or_issues(self):
        """No checklist, or the issues not read: null."""
        for name in ("no checklist", "issues not read"):
            with self.subTest(case=name):
                self.assertIsNone(self.release(name)["unticked"])

    def test_another_tags_checklist_gives_null(self):
        """Planted bug 10 (another tag): the patch v0.1.1 is in progress and the only open
        checklist is v0.1.0's, which ``issues.device_test`` shows: null."""
        report = self.report_of(self.outs["another tag's checklist"][0], 0, "status")
        self.assertEqual(report["release"]["tag"], "v0.1.1")
        self.assertEqual((report["issues"]["device_test"] or {}).get("tag"), TAG)
        self.assertIn("unticked", report["release"])
        self.assertIsNone(report["release"]["unticked"])


class AcceptStepTests(FlowCase):
    """Step S8 contract 5.4: the ``accept`` step's action text."""

    def test_step_text(self):
        """Troy accepted: the text report says that PM4 dates the changelog section and that
        accept-version runs with ``--not-run`` from ``release.not_run``; the old text is gone;
        ``next`` is still the step ``accept`` of PM4."""
        bodies = [*RUN1, accepted("Not run: v0.1-S04")]
        text, json_out = parallel(lambda as_json: status_run(release_steps(),
                                                             release_fakes(*bodies),
                                                             json_report=as_json)[0],
                                  [False, True])
        self.assert_exit(text, 0)
        self.assertIn(STEP_TEXT, text.stdout)
        self.assertNotIn(OLD_STEP, text.stdout)
        report = self.report_of(json_out, 0, "status")
        self.assertEqual((report["next"]["action"], report["next"]["step"],
                          report["next"]["task"]), ("release", "accept", "PM4"))


def two_versions() -> list:
    """v0.1.0 released with v0.1-S04 and v0.1-S05 not run, and v0.2's plan naming v0.2-S02."""
    features = (*RELEASE_FEATURES, replace(F03, version="v0.2"))
    v2 = version_plan_files("v0.2", ["F03"], acceptance=[(D2, "Accepted as v0.2.0; not run: "
                                                              "v0.2-S02", "None")])
    files = project_files(features, extra={**v01_plan(), **v2})
    return ([base_step(files), *stages(F01, 6), *stages(F02, 6), version_tests_step("v0.1"),
             release_step(TAG, v01_plan([(D1, NOT_RUN1, "None")]))])


def progress_run(steps) -> tuple:
    """Clones the origin and runs ``status --write-progress``; returns the run, the file's
    text, and the clone."""
    project = Project(steps)
    out = project.status("--write-progress")
    return out, (project.read(PROGRESS) if project.exists(PROGRESS) else ""), project


class ProgressLineTests(FlowCase):
    """Step S8 contract 5.5: the progress file's line."""

    @classmethod
    def setUpClass(cls):
        """Writes the progress file for each case, side by side."""
        cases = {"one version": released([(D1, NOT_RUN1, "None")]),
                 "two versions": two_versions(),
                 "nothing unrun": released([(D1, f"Accepted as {TAG}", "None")])}
        cls.outs = dict(zip(cases, parallel(progress_run, list(cases.values()))))

    def lines(self, name: str) -> list:
        """A case's progress file lines; the run must exit 0 and write the file."""
        out, text, _ = self.outs[name]
        self.assertIs(self.report_of(out, 0, "status")["progress"]["written"], True)
        return text.split("\n")

    def assert_after_follow_ups(self, name: str, value: str) -> None:
        """The line, once, right after the ``- Follow-ups:`` line."""
        lines = self.lines(name)
        found = [i for i, line in enumerate(lines) if line.startswith(LINE)]
        follow = [i for i, line in enumerate(lines) if line.startswith("- Follow-ups:")]
        self.assertEqual(len(follow), 1, lines)
        self.assertEqual(found, [follow[0] + 1], "\n".join(lines))
        self.assertEqual(lines[found[0]], LINE + value)

    def test_line_right_after_follow_ups(self):
        """Planted bug 11 (missing with something unrun): ``- Not run on Troy's devices: v0.1
        (v0.1-S04, v0.1-S05)`` right after Follow-ups."""
        self.assert_after_follow_ups("one version", "v0.1 (v0.1-S04, v0.1-S05)")

    def test_versions_joined_in_order(self):
        """Two versions with scenarios unrun: ``v0.1 (...); v0.2 (v0.2-S02)``."""
        self.assert_after_follow_ups("two versions", "v0.1 (v0.1-S04, v0.1-S05); v0.2 (v0.2-S02)")

    def test_line_absent_with_nothing_unrun(self):
        """Planted bug 11 (shown with nothing unrun): no such line, and the file's fields are
        the template's nine. Passes on ``origin/main`` by design."""
        lines = self.lines("nothing unrun")
        self.assertEqual([line for line in lines if line.startswith(LINE)], [])
        fields = [m.group(1) for m in (re.match(r"^- ([A-Za-z' -]+):", line) for line in lines)
                  if m]
        self.assertEqual(fields, list(PROGRESS_FIELDS))

    def test_a_change_of_the_line_rebuilds_the_file(self):
        """A file without the line while v0.1 has scenarios unrun is out of date: a plain
        ``status`` rewrites it, says it rebuilt it, and the line is back."""
        out, text, project = self.outs["one version"]
        self.report_of(out, 0, "status")
        self.assertIn("\n" + LINE, text)
        project.write(PROGRESS, "\n".join(line for line in text.split("\n")
                                          if not line.startswith(LINE)))
        report = self.report_of(project.status(), 0, "status")
        self.assertEqual((report["progress"]["written"], report["progress"]["rebuilt"]),
                         (True, True))
        self.assertIn("\n" + LINE + "v0.1 (v0.1-S04, v0.1-S05)\n", project.read(PROGRESS))


def current_runs(steps) -> dict:
    """Clones the origin, runs ``status --write-progress``, then a plain ``status``, then
    ``status --write-progress`` again, with nothing changed between them.

    Returns:
        ``first``, ``plain``, and ``again``: each ``(run, the file's bytes after it)``.
    """
    project = Project(steps)
    runs = {}
    for name, args in (("first", ("--write-progress",)), ("plain", ()),
                       ("again", ("--write-progress",))):
        out = project.status(*args)
        runs[name] = (out, project.read_bytes(PROGRESS) if project.exists(PROGRESS) else b"")
    return runs


def rebuilt_note(report: dict) -> bool:
    """Whether a note says that the progress file was rebuilt (as in ``test_progress``)."""
    return any("progress" in note.lower() and "rebuilt" in note.lower()
               for note in report["notes"])


class ProgressCurrentTests(FlowCase):
    """Step S8 contract 5.5: with the not-run lists unchanged, the file with the line is current.

    The line is read back from the file as it was written, so the state it shows is the same
    and no ``status`` rebuilds the file (``parse(render(view))`` keeps the line, and the file is
    current for the same state)."""

    @classmethod
    def setUpClass(cls):
        """Three runs for each case, side by side."""
        cases = {"one version": released([(D1, NOT_RUN1, "None")]),
                 "two versions": two_versions()}
        cls.runs = dict(zip(cases, parallel(current_runs, list(cases.values()))))
        cls.values = {"one version": "v0.1 (v0.1-S04, v0.1-S05)",
                      "two versions": "v0.1 (v0.1-S04, v0.1-S05); v0.2 (v0.2-S02)"}

    def line_of(self, data: bytes) -> list:
        """The file's ``Not run on Troy's devices`` lines."""
        return [line for line in data.decode("utf-8").replace("\r\n", "\n").split("\n")
                if line.startswith(LINE)]

    def test_unchanged_line_keeps_the_file_current(self):
        """Planted bug "the line not read back, so every status rebuilds the file": after
        ``--write-progress`` wrote the line, a plain ``status`` finds the file current: not
        written, not rebuilt, no rebuilt note, the bytes unchanged."""
        for name, runs in self.runs.items():
            with self.subTest(case=name):
                out, written = runs["first"]
                self.assertIs(self.report_of(out, 0, "status")["progress"]["written"], True)
                self.assertEqual(self.line_of(written), [LINE + self.values[name]])
                out, after = runs["plain"]
                report = self.report_of(out, 0, "status")
                self.assertEqual((report["progress"]["written"], report["progress"]["rebuilt"]),
                                 (False, False))
                self.assertFalse(rebuilt_note(report), report["notes"])
                self.assertEqual(after, written)

    def test_second_write_progress_does_not_rebuild(self):
        """A second ``status --write-progress`` with the same not-run lists writes the file
        without calling it rebuilt, and the line stays as it was."""
        for name, runs in self.runs.items():
            with self.subTest(case=name):
                self.assertEqual(self.line_of(runs["first"][1]), [LINE + self.values[name]])
                out, after = runs["again"]
                report = self.report_of(out, 0, "status")
                self.assertEqual((report["progress"]["written"], report["progress"]["rebuilt"]),
                                 (True, False))
                self.assertFalse(rebuilt_note(report), report["notes"])
                self.assertEqual(self.line_of(after), [LINE + self.values[name]])


if __name__ == "__main__":
    unittest.main()
