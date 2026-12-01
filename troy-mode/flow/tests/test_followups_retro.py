"""Follow-ups at the release and in the retrospective (R25, tstack #146; F07 design 6.7, "The
release (D2)" and "retro"; F08 design 5 and 7; plan after v0.2, section 4.3 and step S3 of 5.2).

Written from the design before the code exists, by an agent that has not seen the
implementation. Black-box, as F07's and F08's tests are: ``status`` and ``retro`` run as
subprocesses on clones of bare origins with the fake gh, which serves every PR with its
``body``, ``comments``, ``state``, ``createdAt``, and ``mergedAt`` from ``gh pr list --state
all``. No ``troyflow`` module is imported. ``test_followups.py`` tests ``status``, the progress
file, and ``note``.

The release: v0.1's features accepted and its version tests merged, the release PR #30 open
after its security review. PR #43's review recorded #43.1 and #43.2, and the merged #47 closed
#43.2. Before each release test, ``next.step`` is ``follow-ups`` while an open follow-up has no
``Follow-up left open: #<PR>.<n>: <why>`` line in the release PR's description.

The retrospective: v0.1.0 (PR #9's release commit) and v0.2.0 (PR #17's), with PR numbers
equal to the steps of the history. Times are set from the commits' own times, so the version's
time, from v0.1.0's release commit to v0.2.0's, is known exactly:

- #4.1 and #4.2, recorded before v0.1.0; #4.2 closed by #6 before v0.1.0; #4.1 still open.
- #11.1 to #11.3, recorded in v0.2's time: #11.1 closed by the merged #13, #11.2 dropped on #14,
  #11.3 taken over by a note for F03. #12.1 and #12.2, recorded then and still open at its
  end; #19, merged after v0.2.0, names #12.2.
- #15.1 and #18.1, recorded after v0.2.0's release commit.
- Free-word deferrals outside a block on #11 (a review), #13 (a ruling), #17 (a security
  review), and #4 (v0.1's); none from a block's lines, Troy's comment, or an attempt.
- On #14 and #15, a drop and a recorded comment between an escalation and its answer.

Planted bugs of plan 5.2 (step S3) caught here:

- "the release step skipped with one open": ``ReleaseStepTests.test_follow_ups_before_the_
  first_release_test`` and ``test_follow_ups_before_a_later_release_test``.
- "a left-open line without a reason accepted": ``ReleaseStepTests.test_left_open_without_a_
  reason_does_not_count``.
- "dropped follow-ups listed as open" in ``retro``: ``RetroFollowUpsTests.test_open``.
- "a drop comment ending a wait", in the wait hours: ``RetroWaitTests.test_hours_do_not_end_at_
  a_drop_or_a_record``.

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_followups*.py" -v
"""

import unittest
from dataclasses import replace
from datetime import datetime, timezone
from typing import Mapping

from flow_helpers import (
    F01, F02, F03, Fakes, FlowCase, Project, accepted_plan_files, base_step, commit_time,
    merged_pr, parallel, release_pr, release_step, release_title, stages, step,
    subject_commits, version_tests_step,
)
from issues_helpers import ALL_LABELS, project_files
from stops_helpers import escalation
from test_followups import (
    at, comment_url, description, gh_comment, gh_issue, gh_pr, id_key, pr_url, review,
    status_cases,
)
from test_release_status import FAILED, RELEASE_PR_NEXT, REVIEWED, TAG, TESTED

# ------------------------------------------------------------------ the release

RT1 = "Check that --help writes nothing to stderr; tests/test_cli.py, F01-T32; Test Engineer"
RT2 = "Name the probes in the doc comment; src/wordcount/f01.py:12; Developer"
WHY = "it needs Troy's laptop, which v0.2's F03 brings"
LEFT = f"Follow-up left open: #43.1: {WHY}"


def release_fakes(body: str, *bodies: str, closed: bool = True, block: bool = True) -> dict:
    """Fakes for the open release PR #30 after its security review.

    Args:
        body: The release PR's description.
        *bodies: Its comments after the security review, oldest first.
        closed: Whether the merged #47 closes #43.2.
        block: Whether #43's review records #43.1 and #43.2.

    Returns:
        Fakes keyword arguments.
    """
    lines = ("Outside this PR:", f"- {RT1}", f"- {RT2}") if block else ("None",)
    found = [gh_pr(41 + i, F01.title(1 + i), created=at(2, 8 + i), merged=at(2, 9 + i))
             for i in range(6)]
    found[2]["comments"] = [gh_comment(43, 4301, review("Code Reviewer", 1, "approved", *lines),
                                       at(2, 10, 30))]
    if closed:
        found.append(gh_pr(47, "[F01 test-fix] Name the probes", created=at(3, 9),
                           merged=at(3, 10), body=description("Follow-ups: #43.2")))
    found += [gh_pr(51 + i, F02.title(1 + i), created=at(4, 8 + i), merged=at(4, 9 + i))
              for i in range(6)]
    on_30 = [gh_comment(30, 3001 + i, text, at(5, 10 + i))
             for i, text in enumerate((REVIEWED,) + bodies)]
    found.append(gh_pr(30, release_title(TAG), "OPEN", created=at(5, 9), body=body,
                       found=on_30))
    return {"prs": [release_pr(30, TAG)], "comments": {30: on_30}, "all_prs": found,
            "labels": list(ALL_LABELS)}


RELEASE_CASES = {
    "one open": release_fakes(description()),
    "left open": release_fakes(description(LEFT)),
    "no reason": release_fakes(description("Follow-up left open: #43.1:")),
    "no reason, no colon": release_fakes(description("Follow-up left open: #43.1")),
    "two open, one left": release_fakes(description(LEFT), closed=False),
    "later run": release_fakes(description(), FAILED),
    "later run, left open": release_fakes(description(LEFT), FAILED),
    "none open": release_fakes(description(), block=False),
}


class ReleaseStepTests(FlowCase):
    """The step ``follow-ups`` before each release test, and ``release.follow_ups`` and
    ``release.left_open`` (design 6.7, "The release (D2)")."""

    @classmethod
    def setUpClass(cls):
        """Runs status once per case, side by side."""
        cls.outs = status_cases({name: (TESTED, kwargs) for name, kwargs in RELEASE_CASES.items()})

    def report(self, name: str) -> dict:
        """A case's status report, exit 0."""
        return self.report_of(self.outs[name][0], 0, "status")

    def release(self, name: str) -> tuple:
        """A case's ``release.follow_ups`` and ``release.left_open``."""
        found = self.report(name)["release"]
        self.assertIsInstance(found, dict)
        return found.get("follow_ups", "missing"), found.get("left_open", "missing")

    def test_follow_ups_before_the_first_release_test(self):
        """Planted bug "the release step skipped with one open": #43.1 is open and the release
        PR has no line for it: ``follow-ups``, where ``release-test`` would come, with the
        release PR's keys; ``release.follow_ups`` names it."""
        report = self.report("one open")
        self.assert_next(report, step="follow-ups", **RELEASE_PR_NEXT)
        self.assertEqual(self.release("one open"), (["#43.1"], []))

    def test_left_open_with_a_reason_goes_on(self):
        """``Follow-up left open: #43.1: <why>`` in the description: the release test, and
        ``left_open`` gives the ID and the reason."""
        self.assert_next(self.report("left open"), step="release-test", **RELEASE_PR_NEXT)
        self.assertEqual(self.release("left open"), ([], [{"id": "#43.1", "why": WHY}]))

    def test_left_open_without_a_reason_does_not_count(self):
        """Planted bug "a left-open line without a reason accepted": the line with nothing
        after the ID's colon, or with no colon: still ``follow-ups``, #43.1 still to resolve."""
        for name in ("no reason", "no reason, no colon"):
            with self.subTest(case=name):
                self.assert_next(self.report(name), step="follow-ups", **RELEASE_PR_NEXT)
                self.assertEqual(self.release(name)[0], ["#43.1"])

    def test_each_open_follow_up_needs_its_line(self):
        """#43.1 and #43.2 are open and only #43.1 has a line: ``follow-ups`` for #43.2."""
        self.assert_next(self.report("two open, one left"), step="follow-ups",
                         **RELEASE_PR_NEXT)
        self.assertEqual(self.release("two open, one left"),
                         (["#43.2"], [{"id": "#43.1", "why": WHY}]))

    def test_follow_ups_before_a_later_release_test(self):
        """Planted bug "the release step skipped with one open": run 1 failed and no bug is
        open, so a release test would run again: ``follow-ups`` first; with the line, the
        release test."""
        self.assert_next(self.report("later run"), step="follow-ups", **RELEASE_PR_NEXT)
        self.assert_next(self.report("later run, left open"), step="release-test",
                         **RELEASE_PR_NEXT)

    def test_none_open_gives_the_release_test(self):
        """No follow-up recorded: the release test, as today. Old code passes this: it is
        behavior that must stay."""
        self.assert_next(self.report("none open"), step="release-test", **RELEASE_PR_NEXT)

    def test_none_open_gives_empty_lists(self):
        """No follow-up recorded: ``release.follow_ups`` and ``release.left_open`` are empty."""
        self.assertEqual(self.release("none open"), ([], []))


# ------------------------------------------------------------------ the retrospective

F02V2 = replace(F02, version="v0.2")
F03V3 = replace(F03, version="v0.3")
RETRO_STEPS = ([base_step(project_files((F01, F02V2, F03V3)))] + stages(F01, 6)
               + [version_tests_step("v0.1"),
                  release_step("v0.1.0", accepted_plan_files("v0.1", ["F01"], ["v0.1.0"]))]
               + stages(F02V2, 6)
               + [version_tests_step("v0.2"),
                  release_step("v0.2.0", accepted_plan_files("v0.2", ["F02"], ["v0.2.0"]),
                               tags=["v0.1.0", "v0.2.0"]),
                  step("[docs] Explain the release in the README",
                       {"README.md": "# wordcount\n\nReleased.\n"})])
NUMBERS = {item.subject: number for number, item in enumerate(RETRO_STEPS, start=1)}
T41 = "Count tabs; src/wordcount/f01.py:7; Developer"
T42 = "Count CRLF line ends; src/wordcount/f01.py:8; Developer"
T111 = "Add a follow-up test for CRLF input; tests/test_f02.py; Test Engineer"
T112 = "Defer the cache to F03; src/wordcount/f02.py:9; Developer"
T113 = "R07: split the loop in f01.py; src/wordcount/f01.py:4; Developer"
T121 = "Check that --help writes nothing to stderr; tests/test_cli.py, F02-T09; Test Engineer"
T122 = "Name the probes in the doc comment; src/wordcount/f02.py:12; Developer"
H4 = "Code Reviewer review, round 1: approved"
H11 = "Code Reviewer review, round 1: changes-requested"
H13 = "Architect ruling, round 3: merge"
H17 = "Security review, run 1: approved"
D4 = "The tabs case is for a later PR."
D11 = "The CRLF case is out of scope for this PR."
D13 = "The cache is deferred to F03."
D17 = "The token check goes in a separate PR."
R4 = f"{H4}\n\n{D4}\n\nOutside this PR:\n- {T41}\n- {T42}"
R11 = (f"{H11}\n\n1. R05: src/wordcount/f02.py:3, add a doc comment.\n{D11}\n\n"
       f"Outside this PR:\n- {T111}\n- {T112}\n* {T113}\n\n"
       "2. Naming: rename count() to count_lines().")
R12 = review("Test Manager", 1, "approved", "Outside this PR:", f"- {T121}", f"- {T122}")
TROY12 = "Let's leave the rest to a later PR."
RULING13 = f"{H13}\n\n1. does not block: the name follows the design.\n{D13}"
ATTEMPT10 = "Developer attempt 1: failed\n\nruff: the deferred import is unused."
DROP14 = "Follow-up dropped: #11.2\n\n\nF03's design takes the cache.\nIt names the module too."
REASON = "F03's design takes the cache."
SEC17 = f"{H17}\n\nFindings: None.\n{D17}"
R18 = review("Code Reviewer", 1, "approved", "Outside this PR:",
             "- Explain the release notes; README.md; Developer")
RECORDED15 = ("Follow-ups recorded: v0.1.0 retrospective\n\n"
              "- Count words in Chinese text; src/wordcount/f01.py:50; Developer")
TAKE113 = "Note for F03, from #11.3, Code Reviewer, round 1\n\nF03 splits the loop of f01.py."
DEP_A, DEP_B = "a new dependency: requests", "a new dependency: chardet"


def stamp(seconds: float) -> str:
    """A GitHub time stamp, in UTC, from seconds since the epoch."""
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def answer(trigger: str) -> str:
    """An ``Answer from Troy: <trigger>`` comment (F07 design 9, D301)."""
    return f"Answer from Troy: {trigger}\n\nKeep it as it is."


def retro_comments(t: Mapping[int, int]) -> dict:
    """Each PR's comments, with times set from the commits' times ``t`` by PR number."""
    v1, v2 = t[9], t[17]
    later = v2 + 86400

    def c(number: int, cid: int, body: str, seconds: float) -> dict:
        """One comment with its URL and time."""
        return gh_comment(number, cid, body, stamp(seconds))
    return {
        4: [c(4, 401, R4, t[4] - 30)],
        10: [c(10, 1001, ATTEMPT10, v1 + 30)],
        11: [c(11, 1101, R11, v1 + 90)],
        12: [c(12, 1201, R12, v1 + 150), c(12, 1202, TROY12, v1 + 160)],
        13: [c(13, 1301, RULING13, v1 + 200)],
        14: [c(14, 1401, escalation(DEP_A, "W6"), v1 + 100 - 1800), c(14, 1402, DROP14, v1 + 100),
             c(14, 1403, answer(DEP_A), v1 + 1900)],
        15: [c(15, 1501, escalation(DEP_B, "W8"), later), c(15, 1502, RECORDED15, later + 900),
             c(15, 1503, answer(DEP_B), later + 2700)],
        17: [c(17, 1701, SEC17, v2 - 30)],
        18: [c(18, 1801, R18, v2 + 30)],
    }


def retro_fakes(project: Project) -> Fakes:
    """The fake gh for the retrospective: the merged PRs, every PR, and the progress issues."""
    shas = subject_commits(project)
    t = {NUMBERS[subject]: commit_time(project, sha) for subject, sha in shas.items()
         if subject in NUMBERS}
    found = retro_comments(t)
    merged_at = dict(t)
    merged_at.update({14: t[9] + 7200, 15: t[17] + 86400 + 3600})
    bodies = {6: description("Follow-ups: #4.2"), 13: description("Follow-ups: #11.1")}
    merged, every = [], []
    for item in RETRO_STEPS:
        number = NUMBERS[item.subject]
        entry = merged_pr(number, item.subject, shas[item.subject])
        entry.update(createdAt=stamp(t[number] - 600), mergedAt=stamp(merged_at[number]),
                     headRefName=f"troy-mode/pr-{number}")
        merged.append(entry)
        every.append(gh_pr(number, item.subject, created=stamp(t[number] - 600),
                           merged=stamp(merged_at[number]), body=bodies.get(number, ""),
                           found=found.get(number, [])))
    every.append(gh_pr(19, "[F02 test-fix] Name the probes", created=stamp(t[17] + 200),
                       merged=stamp(t[17] + 300), body=description("Follow-ups: #12.2")))
    issues = [gh_issue(7, "F01", (), "CLOSED"),
              gh_issue(8, "F02", [gh_comment(8, 801, TAKE113, stamp(t[9] + 110), "issues")])]
    return Fakes(merged=merged, comments=found, all_prs=every, all_issues=issues,
                 labels=list(ALL_LABELS))


_SHARED: dict = {}


def retro_outs() -> dict:
    """``retro --tag v0.2.0`` and ``retro --tag v0.1.0`` on one clone, run once."""
    if "retro" not in _SHARED:
        project = Project(RETRO_STEPS)
        fakes = {tag: retro_fakes(project) for tag in ("v0.2.0", "v0.1.0")}
        outs = parallel(lambda tag: project.run("retro", "--tag", tag, fakes=fakes[tag]),
                        ["v0.2.0", "v0.1.0"])
        _SHARED["retro"] = dict(zip(["v0.2.0", "v0.1.0"], outs))
    return _SHARED["retro"]


def fu(fid: str, number: int, cid: int, text: str, **more) -> dict:
    """One expected entry of retro's ``follow_ups``: ``id``, ``pr``, ``url``, ``text``, and
    the keys of its kind."""
    return {"id": fid, "pr": number, "url": comment_url(number, cid), "text": text, **more}


TAKEN_URL = comment_url(8, 801, "issues")
EXPECTED = {
    "v0.2.0": {
        "opened": [fu("#11.1", 11, 1101, T111), fu("#11.2", 11, 1101, T112),
                   fu("#11.3", 11, 1101, T113), fu("#12.1", 12, 1201, T121),
                   fu("#12.2", 12, 1201, T122)],
        "closed": [fu("#11.1", 11, 1101, T111, by=13)],
        "dropped": [fu("#11.2", 11, 1101, T112, reason=REASON, end_url=comment_url(14, 1402))],
        "taken": [fu("#11.3", 11, 1101, T113, feature="F03", end_url=TAKEN_URL)],
        "open": [fu("#4.1", 4, 401, T41), fu("#12.1", 12, 1201, T121),
                 fu("#12.2", 12, 1201, T122)],
    },
    "v0.1.0": {
        "opened": [fu("#4.1", 4, 401, T41), fu("#4.2", 4, 401, T42)],
        "closed": [fu("#4.2", 4, 401, T42, by=6)],
        "dropped": [], "taken": [],
        "open": [fu("#4.1", 4, 401, T41)],
    },
}
# (PR, the comment's ID, heading, line) of each free-word deferral outside a block.
DEFERRALS = {"v0.2.0": [(11, 1101, H11, D11), (13, 1301, H13, D13), (17, 1701, H17, D17)],
             "v0.1.0": [(4, 401, H4, D4)]}


class RetroCase(FlowCase):
    """Reads the shared retro runs."""

    def report(self, tag: str) -> dict:
        """A tag's retro report, exit 0."""
        return self.report_of(retro_outs()[tag], 0, "retro")

    def kind(self, tag: str, name: str) -> list:
        """One list of ``follow_ups``, sorted by ID, each entry cut to the expected keys."""
        found = self.report(tag).get("follow_ups", "missing")
        self.assertIsInstance(found, dict, f"follow_ups is {found!r}")
        items = found.get(name, "missing")
        self.assertIsInstance(items, list, f"follow_ups.{name} is {items!r}")
        keys = {key for entry in EXPECTED[tag][name] for key in entry} or {"id"}
        return [{key: entry.get(key) for key in sorted(keys)}
                for entry in sorted(items, key=lambda e: id_key(e.get("id")))]

    def expected(self, tag: str, name: str) -> list:
        """The expected list, in the same shape as ``kind``."""
        return [{key: entry[key] for key in sorted(entry)} for entry in EXPECTED[tag][name]]


class RetroFollowUpsTests(RetroCase):
    """``retro``'s ``follow_ups``: the version's time from the previous release commit to its
    own, both by their commit times (design 6.7, ``retro``)."""

    @classmethod
    def setUpClass(cls):
        """Runs retro for both tags once."""
        retro_outs()

    def test_opened(self):
        """Recorded in v0.2's time: #11.1 to #11.3, #12.1, and #12.2; not #4's, from before,
        nor #15.1 and #18.1, from after v0.2.0's release commit."""
        self.assertEqual(self.kind("v0.2.0", "opened"), self.expected("v0.2.0", "opened"))

    def test_closed(self):
        """#11.1, closed by the merged #13, with ``by``; #12.2's closing #19 merged after the
        release commit."""
        self.assertEqual(self.kind("v0.2.0", "closed"), self.expected("v0.2.0", "closed"))

    def test_dropped(self):
        """#11.2, dropped on #14: ``reason`` is the first line under the heading that is not
        blank, and ``end_url`` the drop comment's; ``url`` stays the follow-up's own comment's."""
        self.assertEqual(self.kind("v0.2.0", "dropped"), self.expected("v0.2.0", "dropped"))

    def test_taken(self):
        """#11.3, taken over by the note for F03: ``feature`` and ``end_url``, the note's."""
        self.assertEqual(self.kind("v0.2.0", "taken"), self.expected("v0.2.0", "taken"))

    def test_open(self):
        """Planted bug "dropped follow-ups listed as open": recorded by the end and still open
        then: #4.1, from v0.1's time, and #12.1 and #12.2; not the closed, dropped, or taken."""
        self.assertEqual(self.kind("v0.2.0", "open"), self.expected("v0.2.0", "open"))

    def test_first_version_from_the_start(self):
        """v0.1.0 counts from the first commit: #4.1 and #4.2 opened, #4.2 closed by #6, #4.1
        open."""
        for name in ("opened", "closed", "dropped", "taken", "open"):
            with self.subTest(kind=name):
                self.assertEqual(self.kind("v0.1.0", name), self.expected("v0.1.0", name))


class RetroDeferralTests(RetroCase):
    """``deferrals``, and findings that stop at the block (design 6.7, ``retro``)."""

    @classmethod
    def setUpClass(cls):
        """Runs retro for both tags once."""
        retro_outs()

    def deferrals(self, tag: str) -> list:
        """A tag's ``deferrals``, which must be a list."""
        found = self.report(tag).get("deferrals", "missing")
        self.assertIsInstance(found, list, f"deferrals is {found!r}")
        return found

    def test_deferrals(self):
        """The free-word deferrals outside a block in the version's review, ruling, and
        security review comments, with ``pr``, ``heading``, and ``line``; none from the
        block's heading or lines, Troy's comment, an attempt, or another version's PR."""
        for tag in ("v0.2.0", "v0.1.0"):
            with self.subTest(tag=tag):
                found = sorted((d.get("pr"), d.get("heading"), d.get("line"))
                               for d in self.deferrals(tag))
                self.assertEqual(found, sorted((n, h, line) for n, _, h, line in DEFERRALS[tag]))

    def test_deferral_url(self):
        """Each deferral's ``url`` is its comment's (or its PR's: the design does not say)."""
        for tag in ("v0.2.0", "v0.1.0"):
            for number, cid, _, line in DEFERRALS[tag]:
                with self.subTest(tag=tag, pr=number):
                    found = [d for d in self.deferrals(tag) if d.get("line") == line]
                    self.assertEqual(len(found), 1, self.deferrals(tag))
                    self.assertIn(found[0].get("url"), (comment_url(number, cid), pr_url(number)))

    def test_block_lines_are_no_findings(self):
        """No group, evidence, or ungrouped finding holds a line under ``Outside this PR:``;
        R07, named only in the block, is no group. Old code passes this (it never read a
        bullet as a finding): it is behavior that must stay."""
        report = self.report("v0.2.0")
        groups = report.get("groups") or []
        self.assertNotIn("R07", [g.get("key") for g in groups])
        block = (T111, T112, T113, T121, T122)
        for group in groups:
            for item in group.get("evidence") or []:
                with self.subTest(group=group.get("key")):
                    self.assertFalse([t for t in block if t in str(item.get("text"))], item)
        for item in report.get("ungrouped") or []:
            with self.subTest(ungrouped=item):
                self.assertFalse([t for t in block if t in str(item.get("text"))], item)

    def test_findings_stop_at_the_block(self):
        """Only the lines before ``Outside this PR:`` are findings (design 6.7): #11's finding 1
        (R05), before its block, is grouped, and its numbered "Naming:" line after the block is
        neither grouped nor ungrouped. Added for the planted bug "the block not ending the
        findings", which the tests above let through."""
        report = self.report("v0.2.0")
        groups = {g.get("key"): g for g in report.get("groups") or []}
        self.assertIn(11, (groups.get("R05") or {}).get("prs", []), groups)
        self.assertNotIn(11, (groups.get("naming") or {}).get("prs", []), groups)
        loose = [item for item in report.get("ungrouped") or [] if item.get("pr") == 11]
        self.assertFalse([item for item in loose if "count_lines" in str(item.get("text"))],
                         loose)


class RetroWaitTests(RetroCase):
    """The wait hours do not end at a drop or a recorded comment (design 6.7)."""

    @classmethod
    def setUpClass(cls):
        """Runs retro for both tags once."""
        retro_outs()

    def test_hours_do_not_end_at_a_drop_or_a_record(self):
        """Planted bug "a drop comment ending a wait", in the hours: W6 on #14 waited one hour,
        to the answer, not half an hour to the drop; W8 on #15 three quarters of an hour, not a
        quarter to the recorded comment."""
        waits = self.report("v0.2.0").get("waits") or {}
        self.assertEqual(waits.get("W6"), {"count": 1, "hours": 1.0, "prs": [14]})
        self.assertEqual(waits.get("W8"), {"count": 1, "hours": 0.75, "prs": [15]})


if __name__ == "__main__":
    unittest.main()
