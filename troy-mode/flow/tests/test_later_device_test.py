"""The later device test's checklist and the closing comments (R29, F15; step S8 contract 6).

Written from the step S8 contract, tstack issue #150, and the plan after v0.2 (section 4.8, P8's
F15 clause) before the code. The fixture: v0.1 (F01, F02) accepted with ``Accepted as v0.1.0;
not run: v0.1-S04, v0.1-S05`` (Troy runs v0.1-S02, v0.1-S04, and v0.1-S05), released as v0.1.0,
then bugs fixed and the patch v0.1.1 released, so the newest ``[docs] Release`` commit is
v0.1.1's. Phase 1 renders the later checklist with ``issues --later-device-test v0.1.0``;
phase 2 syncs and reads ``status`` against copies of that body.

Covered:

- Step S8 contract 6.1: ``create`` without a checklist, ``reopen`` and ``edit`` of a closed one,
  today's title; nothing unrun gives the problem sentence, no action, and exit 0; a bad tag is
  exit 2.
- Step S8 contract 6.2: the body's marker lines, head lines (the version to test and its
  commit), help line, boxes (only the marked scenarios, no accept box, no run number), the
  English fold; ticks kept, a body that differs only by ticks not edited.
- Step S8 contract 6.3: a later checklist stays open while one of its scenarios is unrun and is
  rebuilt from its own marker list without the option, from the list now with it; closed after
  ``Device test recorded:`` once none is unrun; an ordinary checklist of a first tag with
  scenarios unrun closes after ``Device test closed:``; a patch's closes as today.
- Step S8 contract 6.4: the ``comment`` action's keys, argv, and exact bodies, right before the
  close, left out when the issue has it; neither heading read as Troy's, and neither ends
  Troy's earlier comments.
- Step S8 contract 6.5: ``issues.device_test.later`` and the later checklist's ``result``.

Planted bugs of step S8 contract 10 caught here:

- (4) the later checklist holding every scenario of Troy's: ``LaterBodyTests.test_only_the_
  unrun_scenarios``.
- (12) an open later checklist closed by today's rule while a scenario is still unrun:
  ``LaterSyncTests.test_open_later_checklist_stays_open``.
- (13) the closing comment posted again, or missing before the close:
  ``ClosingCommentTests.test_closed_comment_before_the_close``,
  ``test_closed_comment_not_posted_again``, ``LaterSyncTests.test_recorded_comment_before_the_
  close``, and ``test_recorded_comment_not_posted_again``.
- (14) a later checklist's ``result`` needing an accept box: ``LaterStatusTests.test_result_
  ticked_without_an_accept_box``.
- (19) the closing comments read as Troy's: ``LaterStatusTests.test_closing_comments_are_not_
  troys``.

On ``origin/main`` (``098d959``) every test fails (``issues`` there has no
``--later-device-test`` and exits 2; the sync closes without a comment; ``device_test`` has no
``later``), except three that pass there by design (step S8 contract 6.1, 6.3.3, 6.4, and 11):
``LaterCreateTests.test_bad_tag_exits_two`` (a bad tag is exit 2, as an unknown option is
today), ``ClosingCommentTests.test_patch_checklist_closes_without_a_comment`` (a patch's
checklist closes as today), and ``ClosingCommentTests.test_closed_comment_not_posted_again`` (an
issue that already has the comment is closed with no comment, which is what today's sync does for
every checklist; it guards the step's code against posting the comment twice).

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p test_later_device_test.py -v
"""

import unittest
from pathlib import Path

from flow_helpers import merged_pr, release_title, same_path, step, subject_commits
from issues_helpers import (
    ALL_LABELS, BLOB, HOW_EN, HOW_ZH, TAG, IssuesCase, box_lines, checklist_issue,
    checklist_marker, checklist_title, issues_runs, lines_of, nonblank, split_body,
    status_runs_with, tick,
)
from not_run_helpers import (
    NOT_RUN1, V1_EN, V1_ZH, body_text, closed_body, device_row, patched_release, recorded_body,
    released, v01_plan,
)

D1, D2, D3 = "2026-11-29", "2026-12-02", "2026-12-04"
IDS = ["v0.1-S04", "v0.1-S05"]
LATER = [(D1, NOT_RUN1, "None")]
PATCH = (D2, "Accepted as v0.1.1", "None")
STEPS = patched_release(LATER, [PATCH])
RECORD = "[docs] Record the device test of v0.1.0"
PARTIAL = STEPS + [step(RECORD, v01_plan(LATER + [PATCH, device_row(D3, ["v0.1-S04"],
                                                                    ["v0.1-S05"])]))]
FULL = STEPS + [step(RECORD, v01_plan(LATER + [PATCH, device_row(D3, IDS)]))]
OPTION = ["--later-device-test", TAG]
LATER_MARK = "<!-- troy-mode: later device test -->"
HELP_ZH = ("测完一项、结果和预期一样，就勾上它。哪一项不对，就不勾，写一条评论说明。每一项都勾上后，"
           "troy-mode 记下这次设备测试。")
HELP_EN = ("When a scenario works as expected, tick it. If one does not, leave it unticked and "
           "write a comment. Once every box is ticked, troy-mode records the device test.")
S04, S05 = "**v0.1-S04 ", "**v0.1-S05 "
BOX_S04 = "- [ ] **v0.1-S04 在 Windows Terminal 里读中文**"
BOX_S05 = "- [ ] **v0.1-S05 PT02**"
NOTHING = "v0.1.0 left no scenario unrun on Troy's devices: no later device test."


def fakes(*issues, patch: bool = True) -> dict:
    """The fake gh's answers after v0.1.0 (and v0.1.1) released: the issues given."""
    tags = [TAG, "v0.1.1"] if patch else [TAG]
    return {"all_issues": list(issues), "labels": list(ALL_LABELS), "releases": tags,
            "merged": [merged_pr(40 + 21 * i, release_title(tag)) for i, tag in enumerate(tags)]}


def open_later(body: str, comment_bodies=()) -> dict:
    """The later checklist #9, open, with the body given."""
    return checklist_issue(9, TAG, body, comment_bodies=list(comment_bodies))


class LaterCase(IssuesCase):
    """Runs phase 1 once, then phase 2 on the body it rendered."""

    first: dict = {}
    later: dict = {}
    states: dict = {}
    body: str = ""

    @classmethod
    def setUpClass(cls):
        """Renders the later checklist, then syncs and reads status against copies of it."""
        if LaterCase.first:
            return
        closed = checklist_issue(9, TAG, state="CLOSED", reason="COMPLETED",
                                 comment_bodies=[closed_body(IDS)])
        LaterCase.first = issues_runs({
            "create": (STEPS, fakes(), OPTION),
            "reopen": (STEPS, fakes(closed), OPTION),
            "nothing unrun": (patched_release([(D1, f"Accepted as {TAG}", "None")], [PATCH]),
                              fakes(checklist_issue(9, TAG, state="CLOSED",
                                                    reason="COMPLETED")), OPTION),
            "bad tag": (STEPS, fakes(), ["--later-device-test", "v0.1"]),
        })
        report = LaterCase.first["create"][0].report or {}
        files = [a.get("body_file") for a in report.get("actions", [])
                 if a.get("kind") == "device-test" and a.get("body_file")]
        LaterCase.body = Path(files[0]).read_bytes().decode("utf-8") if files else ""
        body = LaterCase.body
        if not body or BOX_S04 not in body or BOX_S05 not in body:
            return
        one = tick(body, S04)
        both = tick(one, S05)
        stale = one.replace(HELP_ZH, "旧的说明。")
        LaterCase.later = issues_runs({
            "kept": (STEPS, fakes(open_later(one)), []),
            "kept, option": (STEPS, fakes(open_later(one)), OPTION),
            "untouched": (STEPS, fakes(open_later(body)), []),
            "own list": (PARTIAL, fakes(open_later(stale)), []),
            "list now": (PARTIAL, fakes(open_later(one)), OPTION),
            "recorded": (FULL, fakes(open_later(body)), []),
            "recorded already": (FULL, fakes(open_later(body, [recorded_body(IDS)])), []),
        })
        LaterCase.states = status_runs_with({
            "waiting": (STEPS, fakes(open_later(body))),
            "one ticked": (STEPS, fakes(open_later(one))),
            "all ticked": (STEPS, fakes(open_later(both))),
            "comment after closed": (STEPS, fakes(open_later(
                body, [closed_body(IDS), "v0.1-S04 works now."]))),
            "comment before recorded": (STEPS, fakes(open_later(
                body, ["v0.1-S05 is still slow.", recorded_body(IDS)]))),
        })

    def actions(self, outs: dict, name: str) -> list:
        """A case's actions; the run must exit 0 and only read GitHub."""
        self.assertIn(name, outs, "the later checklist was not rendered: "
                      + self.first["create"][0].describe())
        out, fake, _ = outs[name]
        self.assert_read_only(fake)
        return self.issues_report(out)["actions"]

    def rendered(self) -> str:
        """The phase 1 body, with the common shape checked."""
        if not self.body:
            self.fail("no later checklist rendered: " + self.first["create"][0].describe())
        self.assert_body_shape(self.body, checklist_marker(TAG))
        return self.body

    def commit7(self) -> str:
        """The first 7 characters of the ``[docs] Release v0.1.1`` commit."""
        return subject_commits(self.first["create"][2])["[docs] Release v0.1.1"][:7]

    def assert_comment(self, action: dict, project, number: int, body: str) -> None:
        """A ``comment`` action on the checklist, with its body file and exact body."""
        self.assertEqual((action.get("action"), action.get("kind"), action.get("item"),
                          action.get("number")), ("comment", "device-test", TAG, number), action)
        path = self.body_path(project, f"device-test-{TAG}-comment")
        self.assertEqual(action["argv"][:4], ["issue", "comment", str(number), "--body-file"])
        self.assertEqual(len(action["argv"]), 5, action)
        self.assert_file_word(action["argv"][4], path)
        self.assertTrue(same_path(action["body_file"], path), action)
        self.assert_command(action)
        self.assertEqual(body_text(Path(action["body_file"]).read_bytes()), body)


class LaterCreateTests(LaterCase):
    """Step S8 contract 6.1."""

    def test_created_with_todays_title(self):
        """No checklist of v0.1.0: one ``create`` with today's checklist title."""
        actions = self.actions(self.first, "create")
        self.assertEqual(len(actions), 1, actions)
        self.assert_create(actions[0], self.first["create"][2], "device-test", TAG,
                           checklist_title(TAG))

    def test_closed_checklist_is_reopened_and_edited(self):
        """v0.1.0's checklist #9, closed: ``reopen`` and ``edit``, its body the later
        checklist's."""
        actions = self.actions(self.first, "reopen")
        self.assertEqual(sorted((a["action"], a["number"]) for a in actions),
                         [("edit", 9), ("reopen", 9)], actions)
        for action in actions:
            if action["action"] == "reopen":
                self.assert_reopen(action, "device-test", TAG, 9)
            else:
                self.assert_edit(action, self.first["reopen"][2], "device-test", TAG, 9,
                                 checklist_title(TAG))
                self.assertEqual(lines_of(self.body_of(action))[:3],
                                 [checklist_marker(TAG), LATER_MARK,
                                  "<!-- troy-mode: scenarios v0.1-S04,v0.1-S05 -->"])

    def test_nothing_unrun_is_a_problem_without_an_action(self):
        """v0.1 accepted with every scenario: exit 0, the problem sentence, and no checklist
        action."""
        out, fake, _ = self.first["nothing unrun"]
        self.assertEqual(out.code, 0, out.describe())
        self.assertIn(NOTHING, (out.report or {}).get("problems", []), out.describe())
        self.assertEqual([a for a in out.report.get("actions", [])
                          if a.get("kind") == "device-test"], [])
        self.assert_read_only(fake)

    def test_bad_tag_exits_two(self):
        """``--later-device-test v0.1``: exit 2. Passes on ``origin/main`` by design."""
        self.assert_exit(self.first["bad tag"][0], 2)


class LaterBodyTests(LaterCase):
    """Step S8 contract 6.2: the later checklist's body."""

    def test_marker_lines(self):
        """The checklist marker, the later marker, and the scenarios marker, first."""
        self.assertEqual(lines_of(self.rendered())[:3],
                         [checklist_marker(TAG), LATER_MARK,
                          "<!-- troy-mode: scenarios v0.1-S04,v0.1-S05 -->"])

    def test_head_lines(self):
        """The header with the version to test (v0.1.1, the newest release commit's tag) and
        its commit, the plan's link, the features line, and the help line, in both parts."""
        chinese, english = (nonblank(part) for part in split_body(self.rendered()))
        commit = self.commit7()
        self.assertEqual(chinese[3:7], [
            f"**在你的设备上测试 v0.1.0 没有运行的场景** · 要测的版本：v0.1.1 · 提交：{commit}",
            f"[版本测试方案]({BLOB}{V1_ZH})",
            "功能：F01 数单词（在 main 上通过测试）；F02 数行数（在 main 上通过测试）", HELP_ZH])
        self.assertEqual(english[:4], [
            f"**Test the scenarios of v0.1.0 that were not run, on your devices** · version to "
            f"test: v0.1.1 · commit: {commit}", f"[version test plan]({BLOB}{V1_EN})",
            "Features: F01 Count words (Passes tests on main); F02 Count lines (Passes tests on "
            "main)", HELP_EN])

    def test_only_the_unrun_scenarios(self):
        """Planted bug 4: boxes for v0.1-S04 and v0.1-S05 only, unticked, rendered as today;
        no v0.1-S02, no accept box, no other box."""
        chinese, english = split_body(self.rendered())
        self.assertEqual(box_lines(chinese), [BOX_S04, BOX_S05])
        self.assert_in_order(chinese, [BOX_S04, "  步骤：在 Windows Terminal 里对中文文件运行 wc",
                                       "  预期：显示统计结果，中文可读", BOX_S05,
                                       "  设备：Troy 的笔记本。", "  步骤：负载：100 MB 文件；持续时间：3 次",
                                       "  预期：PT02"])
        self.assert_in_order(english, ["v0.1-S04 Read Chinese text in Windows Terminal",
                                       "v0.1-S05 PT02",
                                       "Device: Troy's laptop. Steps: Load: 100 MB file; "
                                       "duration: 3 runs Expected: PT02"])
        text = "\n".join(chinese + english)
        for left_out in ("v0.1-S02", "在 Troy 的笔记本上统计", "Count on Troy's laptop"):
            self.assertNotIn(left_out, text)

    def test_no_run_number_no_release_pr_no_accept_box(self):
        """Neither ``第 1 轮`` nor ``run 1``, no release PR line, no accept box, and today's
        help lines (``全部通过后，勾最后一项``) are not used."""
        body = self.rendered()
        for word in ("第 1 轮", "run 1", "发布 PR", "Release PR", "我接受", HOW_ZH, HOW_EN):
            self.assertNotIn(word, body)


class LaterSyncTests(LaterCase):
    """Step S8 contract 6.2 and 6.3: later syncs of the later checklist."""

    def test_ticks_alone_cause_no_edit(self):
        """Troy ticked v0.1-S04: no action, with or without the option."""
        for name in ("kept", "kept, option"):
            with self.subTest(case=name):
                self.assertEqual(self.actions(self.later, name), [])

    def test_open_later_checklist_stays_open(self):
        """Planted bug 12: v0.1.0 is released and its scenarios still unrun: the open later
        checklist is neither closed nor changed."""
        self.assertEqual(self.actions(self.later, "untouched"), [])

    def test_rebuilt_from_its_own_marker_list(self):
        """A device test ran v0.1-S04, v0.1-S05 is still unrun, and the body is out of date:
        without the option, an ``edit`` that keeps both marked scenarios and the tick."""
        actions = self.actions(self.later, "own list")
        self.assertEqual(len(actions), 1, actions)
        self.assert_edit(actions[0], self.later["own list"][2], "device-test", TAG, 9,
                         checklist_title(TAG))
        body = self.body_of(actions[0])
        self.assertEqual(lines_of(body)[:3], [checklist_marker(TAG), LATER_MARK,
                                              "<!-- troy-mode: scenarios v0.1-S04,v0.1-S05 -->"])
        chinese, _ = split_body(body)
        self.assertEqual(box_lines(chinese), [BOX_S04.replace("- [ ]", "- [x]"), BOX_S05])
        self.assertIn(HELP_ZH, chinese)

    def test_option_takes_the_list_now(self):
        """With ``--later-device-test v0.1.0``: the scenarios still unrun now, v0.1-S05 only."""
        actions = self.actions(self.later, "list now")
        self.assertEqual(len(actions), 1, actions)
        self.assert_edit(actions[0], self.later["list now"][2], "device-test", TAG, 9,
                         checklist_title(TAG))
        body = self.body_of(actions[0])
        self.assertEqual(lines_of(body)[2], "<!-- troy-mode: scenarios v0.1-S05 -->")
        self.assertEqual(box_lines(split_body(body)[0]), [BOX_S05])

    def test_recorded_comment_before_the_close(self):
        """Planted bug 13 (missing): every marked scenario ran: ``comment`` with ``Device test
        recorded: v0.1.0`` naming them, right before ``close`` as completed."""
        actions = self.actions(self.later, "recorded")
        self.assertEqual([a["action"] for a in actions], ["comment", "close"], actions)
        self.assert_comment(actions[0], self.later["recorded"][2], 9, recorded_body(IDS))
        self.assert_close(actions[1], "device-test", TAG, 9, "completed")

    def test_recorded_comment_not_posted_again(self):
        """Planted bug 13 (again): the issue has the comment already: only the close."""
        actions = self.actions(self.later, "recorded already")
        self.assertEqual(len(actions), 1, actions)
        self.assert_close(actions[0], "device-test", TAG, 9, "completed")


class LaterStatusTests(LaterCase):
    """Step S8 contract 6.4 and 6.5: ``status`` on the later checklist."""

    def issues(self, name: str) -> dict:
        """A case's ``issues`` part."""
        self.assertIn(name, self.states, "the later checklist was not rendered: "
                      + self.first["create"][0].describe())
        out, fake, _ = self.states[name]
        report = self.report_of(out, 0, "status")
        self.assert_read_only(fake)
        return report.get("issues") or {}

    def device_test(self, name: str) -> dict:
        """A case's ``issues.device_test``, which must be checklist #9 of v0.1.0."""
        found = self.issues(name).get("device_test") or {}
        self.assertEqual((found.get("number"), found.get("tag")), (9, TAG), found)
        return found

    def test_later_is_true(self):
        """``later`` is true, and the scenarios are the two marked ones."""
        found = self.device_test("waiting")
        self.assertIs(found.get("later"), True)
        self.assertEqual(found.get("scenarios"), [{"id": "v0.1-S04", "ticked": False},
                                                  {"id": "v0.1-S05", "ticked": False}])

    def test_result_waiting_until_every_box(self):
        """None or one of the two ticked: ``waiting``, never ``incomplete``."""
        for name in ("waiting", "one ticked"):
            with self.subTest(case=name):
                self.assertEqual(self.device_test(name).get("result"), "waiting")

    def test_result_ticked_without_an_accept_box(self):
        """Planted bug 14: both boxes ticked, and there is no accept box: ``ticked``."""
        self.assertEqual(self.device_test("all ticked").get("result"), "ticked")

    def test_closing_comments_are_not_troys(self):
        """Planted bug 19: ``Device test closed:`` is not one of Troy's comments, and Troy's
        later comment counts; ``Device test recorded:`` neither counts nor ends Troy's earlier
        comment."""
        for name, bodies in (("comment after closed", ["v0.1-S04 works now."]),
                             ("comment before recorded", ["v0.1-S05 is still slow."])):
            with self.subTest(case=name):
                found = [c for c in self.issues(name).get("troy_comments", [])
                         if c.get("issue") == 9]
                self.assertEqual(found, [{"issue": 9, "kind": "device-test", "item": TAG,
                                          "bodies": bodies}])


class ClosingCommentTests(LaterCase):
    """Step S8 contract 6.3 rule 3 and 6.4: an ordinary checklist closed with its release."""

    @classmethod
    def setUpClass(cls):
        """Syncs each case side by side."""
        cls.outs = issues_runs({
            "closed comment": (released(LATER), fakes(checklist_issue(9, TAG), patch=False)),
            "closed comment already": (released(LATER), fakes(
                checklist_issue(9, TAG, comment_bodies=[closed_body(IDS)]), patch=False)),
            "patch checklist": (patched_release(LATER, [PATCH]),
                                fakes(checklist_issue(61, "v0.1.1"))),
        })

    def actions(self, outs: dict, name: str) -> list:
        """A case's actions; the run must exit 0 and only read GitHub."""
        out, fake, _ = outs[name]
        self.assert_read_only(fake)
        return self.issues_report(out)["actions"]

    def test_closed_comment_before_the_close(self):
        """Planted bug 13 (missing): v0.1.0 released with v0.1-S04 and v0.1-S05 unrun: the
        open checklist gets ``Device test closed: v0.1.0`` naming them, right before its
        close as completed."""
        actions = self.actions(self.outs, "closed comment")
        self.assertEqual([a["action"] for a in actions], ["comment", "close"], actions)
        self.assert_comment(actions[0], self.outs["closed comment"][2], 9, closed_body(IDS))
        self.assert_close(actions[1], "device-test", TAG, 9, "completed")

    def test_closed_comment_not_posted_again(self):
        """Planted bug 13 (again): the issue has a comment headed ``Device test closed:
        v0.1.0``: only the close."""
        actions = self.actions(self.outs, "closed comment already")
        self.assertEqual(len(actions), 1, actions)
        self.assert_close(actions[0], "device-test", TAG, 9, "completed")

    def test_patch_checklist_closes_without_a_comment(self):
        """v0.1.1's checklist, a patch's, closes as today, with no comment, though v0.1 has
        scenarios unrun. Passes on ``origin/main`` by design."""
        actions = self.actions(self.outs, "patch checklist")
        self.assertEqual(len(actions), 1, actions)
        self.assert_close(actions[0], "device-test", "v0.1.1", 61, "completed")


if __name__ == "__main__":
    unittest.main()
