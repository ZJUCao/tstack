"""Waits that end when Troy answers (plan after v0.2, section 4.1 and step S1 of 5.2; tstack #145
fault 1, D301; F07 design 8.4 and 9; F18 design 4.1 and 4.2).

Written from the plan and the points its build settled, before the code exists. Black-box, as
F07's and F18's tests are: ``status`` and ``retro`` run as subprocesses on clones of bare
origins with the fake gh. Only ``troyflow.github``, ``troyflow.issuedata``, and
``troyflow.waits`` are imported, for the three functions the build names: ``is_f07``,
``read_comments`` (its new ``answered``), ``by_troy_mode``, and ``wait_of``.

The fault (#145, section 1): an escalation Troy answered in chat stayed the PR's wait until the
next heading, and a merged release PR's ``W4`` text was carried as the wait while ``next`` was
``tag``. The change: a new heading, ``Answer from Troy: <the escalation's trigger>`` with
Troy's words under it, posted where the escalation was (the PR, or the bug's issue), is one of
troy-mode's own headings and ends the wait without being Troy's comment, a round, or an
attempt; a carried wait that names ``PR #<n>`` is dropped when that PR is not open or answered,
and one that names ``issue #<n>`` when that issue is answered; ``retro``'s wait hours end at
the answer.

Planted bugs of plan 5.2 (step S1) caught here:

- "the wait dropped while its PR is open": ``CarriedWaitTests.test_wait_on_an_open_pr_is_kept``,
  ``test_a_heading_after_the_answer_keeps_the_wait``, and ``test_the_first_pr_named_decides``.
- "the answer read as Troy's comment": ``PrAnswerTests.test_answer_is_not_troys_comment`` and
  ``test_answered_pr_beside_a_waiting_one_does_not_wait``.
- "the heading missing from troy-mode's own": ``HeadingTests.test_answer_is_troy_modes_on_a_pr``
  and ``test_answer_is_troy_modes_on_an_issue``; on a PR,
  ``PrAnswerTests.test_answer_is_not_troys_comment`` and
  ``CarriedWaitTests.test_answer_on_the_named_pr_drops_the_wait``; on an issue,
  ``IssueWaitTests.test_answer_on_the_issue_drops_the_wait``.
- "the answer ending a wait on another PR":
  ``PrAnswerTests.test_answer_on_another_pr_leaves_this_pr_waiting``,
  ``CarriedWaitTests.test_answer_on_another_open_pr_keeps_the_wait``, and, for issues,
  ``IssueWaitTests.test_answer_on_another_issue_keeps_the_wait``.
- "the hours running to the next heading":
  ``RetroAnswerTests.test_hours_end_at_the_answer``.

Also covered: a later ``Waiting for Troy:`` after the answer waits again
(``PrAnswerTests.test_a_later_request_waits_again``, ``HeadingTests.test_answered``); the
answer is no round or attempt (``PrAnswerTests.test_answer_is_no_round_or_attempt``); and the
skill's and F07 design's text (``TextTests``).

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_answered_waits.py" -v
"""

import unittest
from dataclasses import replace

from flow_helpers import (
    F01, F02, PLUGIN_ROOT, PROGRESS, Fakes, FlowCase, Project, accepted_plan_files, base_step,
    bug_step, comments, fake_status_runs, merged_pr, parallel, pr, progress_fields,
    release_step, stage_pr, stages, subject_commits, version_tests_step,
)
from issues_helpers import ALL_LABELS, gh_issue, project_files
from stops_helpers import attempt, engine_module, escalation, review, timed, waiting, when
from test_entry_skill import SKILL, section, split_skill
from test_release_status import RELEASED

STAGE3 = [base_step(), *stages(F01, 2)]          # F01's stage 3 (mock) is next
DESIGN = [base_step()]                           # F01's stage 1 (design) is next
CRASH = "Crash on empty history"
BUG = [*STAGE3, bug_step("B12", "test", CRASH)]  # B12's PR B is next, before any PR B opens
NOTHING = "- Waiting on Troy: Nothing\n"
BAD_GATEWAY = "HTTP 502: Bad Gateway (https://api.github.com/graphql)"
DOCS_TITLE = "[docs] Update the F01 design"
README = "Update the README"                     # open, but not troy-mode's: no current work
LICENSE = "Update the license"

T_REQUIREMENTS = "the mock needs a change of the requirements: count blank lines"
T_DESIGN = "the security review asks to change a risk that Troy accepted in the F01 design"
T_RIGHTS = "gh pr merge was refused for a branch troy-mode did not push"
T_REFUSAL = "a permission refused the push of the README branch"
T_DEPENDENCY = "a new dependency: requests"
T_OTHER_BUG = "a new dependency: chardet"
WORDS = "按推荐做：不改需求，空行不算。"


def answer(trigger: str, *words: str) -> str:
    """An ``Answer from Troy: <trigger>`` comment with Troy's words, as written, under it."""
    return f"Answer from Troy: {trigger}\n\n" + "\n".join(words or ("Keep it as it is.",))


def note_for(feature_id: str = "F02") -> str:
    """A note for a later feature, which no wait's end and no last comment counts."""
    return f"Note for {feature_id}, from Troy, in chat\n\nCount blank lines in {feature_id} too."


# ---------------------------------------------------------------- the functions

class HeadingTests(unittest.TestCase):
    """The heading is troy-mode's on a PR and on an issue, no wait, and ``answered`` reads it."""

    @classmethod
    def setUpClass(cls):
        """Imports the three modules once; a missing one fails each test that needs it."""
        cls.modules, cls.missing = {}, {}
        for name in ("github", "issuedata", "waits"):
            try:
                cls.modules[name] = engine_module(name)
            except AssertionError as exc:
                cls.missing[name] = str(exc)

    def module(self, name: str):
        """One module, or a failure that names why it could not be imported."""
        if name not in self.modules:
            self.fail(self.missing[name])
        return self.modules[name]

    def test_answer_is_troy_modes_on_a_pr(self):
        """Planted bug "the heading missing from troy-mode's own": ``is_f07`` is true for the
        heading as a first line, and false when the heading is not the first line."""
        github = self.module("github")
        for body in (answer(T_REQUIREMENTS, WORDS), answer(T_DEPENDENCY),
                     "Answer from Troy: " + T_DESIGN):
            with self.subTest(body=body):
                self.assertTrue(github.is_f07(body))
        self.assertFalse(github.is_f07("Thanks.\n" + answer(T_DEPENDENCY)))

    def test_answer_is_troy_modes_on_an_issue(self):
        """Planted bug "the heading missing from troy-mode's own", on an issue:
        ``by_troy_mode`` is true for the heading."""
        issuedata = self.module("issuedata")
        for body in (answer(T_DEPENDENCY, WORDS), answer(T_OTHER_BUG)):
            with self.subTest(body=body):
                self.assertTrue(issuedata.by_troy_mode(body))

    def test_answer_is_no_wait(self):
        """``wait_of`` gives None for the answer: it waits for nothing."""
        waits = self.module("waits")
        self.assertIsNone(waits.wait_of(answer(T_REQUIREMENTS, WORDS)))

    def test_answered(self):
        """``read_comments(bodies).answered`` is true only when troy-mode's last comment is the
        answer: Troy's comment after it changes nothing, a later heading (a review or a new
        request) ends it, and no answer, Troy's own reply, or the heading inside a line is
        not one."""
        github = self.module("github")
        esc = escalation(T_REQUIREMENTS, "W6")
        ans = answer(T_REQUIREMENTS, WORDS)
        cases = {
            "answer last": ([esc, ans], True),
            "Troy after the answer": ([esc, ans, "Thanks, go on."], True),
            "review after the answer": ([esc, ans, review("Code Reviewer", 1, "approved")],
                                        False),
            "request after the answer": ([esc, ans, waiting(wait="W3")], False),
            "escalation only": ([esc], False),
            "nothing": ([], False),
            "Troy's own reply": ([esc, WORDS], False),
            "heading not first": ([esc, "Thanks.\n" + ans], False),
        }
        for name, (bodies, expected) in cases.items():
            with self.subTest(case=name):
                found = github.read_comments(bodies)
                self.assertIs(getattr(found, "answered", "missing"), expected)


# ------------------------------------------------------------- a PR's wait

ANSWERED_BODIES = (review("Code Reviewer", 1, "changes-requested", "Naming: rename count()."),
                   attempt("Developer", 1), attempt("Developer", 2),
                   escalation(T_REQUIREMENTS, "W6"), answer(T_REQUIREMENTS, WORDS))
PR_CASES = {
    "answered": (STAGE3, {43: ANSWERED_BODIES}, [stage_pr(43, F01, 3)]),
    "not answered": (STAGE3, {43: ANSWERED_BODIES[:-1]}, [stage_pr(43, F01, 3)]),
    "Troy after the answer": (STAGE3, {43: (*ANSWERED_BODIES, "Thanks, go on.")},
                              [stage_pr(43, F01, 3)]),
    "waits again": (DESIGN, {41: (review("Architect", 1, "approved"), escalation(T_DESIGN, "W6"),
                                  answer(T_DESIGN, WORDS), waiting(wait="W3"))},
                    [stage_pr(41, F01, 1)]),
    # The docs PR #44 is a side PR, continued before the stage PR #43 (part 2 note, next).
    "current waits, other answered": (
        STAGE3, {43: (escalation(T_RIGHTS, "W9"), answer(T_RIGHTS)),
                 44: (escalation(T_DESIGN, "W6"),)},
        [stage_pr(43, F01, 3), pr(44, DOCS_TITLE, "troy-mode/f01-docs")]),
    "current answered, other waits": (
        STAGE3, {43: (escalation(T_DEPENDENCY, "W8"),),
                 44: (escalation(T_DESIGN, "W6"), answer(T_DESIGN, WORDS))},
        [stage_pr(43, F01, 3), pr(44, DOCS_TITLE, "troy-mode/f01-docs")]),
}


class PrAnswerTests(FlowCase):
    """``Answer from Troy:`` on a PR ends its escalation, and only its own (plan 4.1, B)."""

    @classmethod
    def setUpClass(cls):
        """Runs status once per case, side by side."""
        cases = {name: (steps, {"prs": prs,
                                "comments": {n: comments(*b) for n, b in by_pr.items()}})
                 for name, (steps, by_pr, prs) in PR_CASES.items()}
        cls.outs = fake_status_runs(cases)

    def report(self, name: str) -> dict:
        """The case's status report, exit 0."""
        return self.report_of(self.outs[name][0], 0, "status")

    def entry(self, name: str, number: int) -> dict:
        """The case's open PR entry of one number."""
        found = [p for p in self.report(name)["open_prs"] if p["number"] == number]
        self.assertEqual(len(found), 1, self.report(name)["open_prs"])
        return found[0]

    def waits(self, entry: dict) -> tuple:
        """An entry's ``waiting_for_troy``, ``escalated``, and ``wait``."""
        return entry["waiting_for_troy"], entry["escalated"], entry.get("wait", "missing")

    def test_answer_ends_the_escalation(self):
        """After the W6 escalation and the answer, PR #43 waits for nothing, and neither does
        the report; without the answer it waits on W6."""
        self.assertEqual(self.waits(self.entry("answered", 43)), (False, False, None))
        report = self.report("answered")
        self.assertEqual((report["waiting_on_troy"], report.get("wait", "missing")), (None, None))
        self.assertEqual(self.waits(self.entry("not answered", 43)), (True, True, "W6"))
        twin = self.report("not answered")
        self.assertEqual((twin["waiting_on_troy"], twin.get("wait")),
                         (f"W6, PR #43: Escalation: {T_REQUIREMENTS}", "W6"))

    def test_answer_is_not_troys_comment(self):
        """Planted bug "the answer read as Troy's comment": ``troy_comments`` stays empty after
        the answer, and holds only Troy's own words posted after it."""
        self.assertEqual(self.entry("answered", 43)["troy_comments"], [])
        self.assertEqual(self.entry("Troy after the answer", 43)["troy_comments"],
                         ["Thanks, go on."])

    def test_answer_is_no_round_or_attempt(self):
        """Round 1 and two attempts, with the answer as without it, in the entry and in
        ``next``."""
        answered, twin = self.entry("answered", 43), self.entry("not answered", 43)
        self.assertEqual((answered["rounds"], answered["attempts"]), (1, 2))
        self.assertEqual((answered["rounds"], answered["attempts"]),
                         (twin["rounds"], twin["attempts"]))
        nxt = self.report("answered")["next"]
        self.assertEqual((nxt.get("action"), nxt.get("pr"), nxt.get("rounds"),
                          nxt.get("attempts")), ("continue-pr", 43, 1, 2))

    def test_a_later_request_waits_again(self):
        """``Waiting for Troy: approve this PR`` with ``Wait: W3`` after the answer: PR #41
        waits again, on W3."""
        self.assertEqual(self.waits(self.entry("waits again", 41)), (True, False, "W3"))
        report = self.report("waits again")
        self.assertEqual((report["waiting_on_troy"], report.get("wait")),
                         ("W3, PR #41: Waiting for Troy: approve this PR", "W3"))

    def test_answer_on_another_pr_leaves_this_pr_waiting(self):
        """Planted bug "the answer ending a wait on another PR": #43's answer leaves the docs
        PR #44, the current work, waiting on W6; #44's answer leaves #43 waiting on W8."""
        self.assertEqual(self.waits(self.entry("current waits, other answered", 44)),
                         (True, True, "W6"))
        report = self.report("current waits, other answered")
        self.assertEqual((report["waiting_on_troy"], report.get("wait")),
                         (f"W6, PR #44: Escalation: {T_DESIGN}", "W6"))
        self.assertEqual(self.waits(self.entry("current answered, other waits", 43)),
                         (True, True, "W8"))

    def test_answered_pr_beside_a_waiting_one_does_not_wait(self):
        """The answered PR of each pair waits for nothing, and has no comment of Troy's."""
        for name, number in (("current waits, other answered", 43),
                             ("current answered, other waits", 44)):
            with self.subTest(case=name):
                entry = self.entry(name, number)
                self.assertEqual(self.waits(entry), (False, False, None))
                self.assertEqual(entry["troy_comments"], [])


# ----------------------------------------------------------- a carried wait

def bug_issue(number: int, *bodies: str) -> dict:
    """An open bug issue with its comments, oldest first, as ``gh issue list --state all``
    gives it."""
    return gh_issue(number, CRASH if number == 12 else "Wrong count of tabs",
                    "Steps to reproduce: run wc on an empty history.", ("bug",), bodies)


def issue_fakes(*issues: dict, unreadable: bool = False) -> dict:
    """Fakes for bug issues, served by ``gh issue list --state all`` and ``gh issue view``."""
    kwargs = {"all_issues": list(issues), "issue_views": {i["number"]: i for i in issues},
              "labels": list(ALL_LABELS)}
    if unreadable:
        kwargs["fail_on"] = [(["issue", "list", "--state", "all"], BAD_GATEWAY),
                             (["issue", "view"], BAD_GATEWAY)]
    return kwargs


def open_prs(*entries: tuple) -> dict:
    """Fakes for open PRs given as ``(number, title, bodies)``."""
    return {"prs": [pr(number, title, f"update-{number}") for number, title, _ in entries],
            "comments": {number: comments(*bodies) for number, _, bodies in entries}}


ISSUE_LINE = f"W8, issue #12: Escalation: {T_DEPENDENCY}"
PR44_LINE = f"W9, PR #44: Escalation: {T_REFUSAL}"
ESC_44 = escalation(T_REFUSAL, "W9")
ANS_44 = answer(T_REFUSAL, WORDS)
ESC_12 = escalation(T_DEPENDENCY, "W8")
ANS_12 = answer(T_DEPENDENCY, WORDS)
# Each case: (seed, the carried "Waiting on Troy" text, the fakes' answers).
CARRY_CASES = {
    "#145": ("released", "W4, PR #30: Waiting for Troy: accept v0.1.0", {}),
    "PR not open": ("stage", "W3, PR #41: Waiting for Troy: approve this PR", {}),
    "PR open": ("stage", PR44_LINE, open_prs((44, README, ()))),
    "PR open, escalated": ("stage", PR44_LINE, open_prs((44, README, (ESC_44,)))),
    "PR answered": ("stage", PR44_LINE, open_prs((44, README, (ESC_44, ANS_44)))),
    "PR answered, then Troy": ("stage", PR44_LINE,
                               open_prs((44, README, (ESC_44, ANS_44, "Thanks.")))),
    "PR heading after the answer": ("stage", PR44_LINE, open_prs(
        (44, README, (ESC_44, ANS_44, review("Code Reviewer", 1, "approved"))))),
    "answer on another PR": ("stage", PR44_LINE, open_prs(
        (44, README, (ESC_44,)),
        (45, LICENSE, (escalation(T_RIGHTS, "W9"), answer(T_RIGHTS))))),
    "first named not open": ("stage", f"W9, PR #41: Escalation: {T_REFUSAL}, as on PR #44",
                             open_prs((44, README, ()))),
    "first named open": ("stage", f"W9, PR #44: Escalation: {T_REFUSAL}, as on PR #41",
                         open_prs((44, README, ()))),
    "names neither": ("stage", "W5, pick the rules to keep", {}),
    "chat only": ("stage", f"W6, Escalation: {T_REQUIREMENTS}", {}),
    "issue answered": ("bug", ISSUE_LINE, issue_fakes(bug_issue(12, ESC_12, ANS_12))),
    "issue answered, then a note": ("bug", ISSUE_LINE, issue_fakes(
        bug_issue(12, ESC_12, ANS_12, note_for("F02")))),
    "issue not answered": ("bug", ISSUE_LINE, issue_fakes(bug_issue(12, ESC_12))),
    "issue heading after the answer": ("bug", ISSUE_LINE, issue_fakes(
        bug_issue(12, ESC_12, ANS_12, "Reply to Troy\n\nThe fix goes in PR B."))),
    "issues unreadable": ("bug", ISSUE_LINE, issue_fakes(bug_issue(12, ESC_12, ANS_12),
                                                         unreadable=True)),
    "answer on another issue": ("bug", ISSUE_LINE, issue_fakes(
        bug_issue(12, ESC_12),
        bug_issue(13, escalation(T_OTHER_BUG, "W8"), answer(T_OTHER_BUG)))),
}
SEEDS = {"stage": STAGE3, "bug": BUG, "released": RELEASED}


def seed_text(steps) -> str:
    """The progress file a plain status writes for this work, with nothing waiting."""
    project = Project(steps)
    project.status()
    text = project.read(PROGRESS)
    if NOTHING not in text:
        raise AssertionError(f"the seed's progress file has no {NOTHING!r}:\n{text}")
    return text


class CarryCase(FlowCase):
    """Runs every carried-wait case once, side by side, for the classes below."""

    outs: dict = {}

    @classmethod
    def setUpClass(cls):
        """Writes each seed's progress file, then one clone per case with its carried line."""
        if CarryCase.outs:
            return
        names = list(SEEDS)
        seeds = dict(zip(names, parallel(seed_text, [SEEDS[n] for n in names])))

        def run(case):
            """A clone waiting on the line, and ``status --write-progress`` with the fakes."""
            seed, line, kwargs = case
            project = Project(SEEDS[seed])
            project.write(PROGRESS, seeds[seed].replace(NOTHING, f"- Waiting on Troy: {line}\n"))
            out = project.status("--write-progress", fakes=Fakes(**kwargs))
            text = project.read(PROGRESS) if project.exists(PROGRESS) else ""
            return out, text
        cases = list(CARRY_CASES)
        CarryCase.outs = dict(zip(cases, parallel(run, [CARRY_CASES[n] for n in cases])))

    def assert_dropped(self, name: str) -> None:
        """No wait in the report, and ``Nothing`` in the file it wrote."""
        out, text = self.outs[name]
        report = self.report_of(out, 0, "status")
        self.assertEqual((report["waiting_on_troy"], report.get("wait", "missing")), (None, None))
        self.assertIs(report["progress"]["written"], True)
        self.assertEqual(progress_fields(text).get("Waiting on Troy"), "Nothing")

    def assert_kept(self, name: str) -> None:
        """The carried text and its ID in the report, and the text in the file it wrote."""
        line = CARRY_CASES[name][1]
        out, text = self.outs[name]
        report = self.report_of(out, 0, "status")
        self.assertEqual((report["waiting_on_troy"], report.get("wait")),
                         (line, line.split(",")[0]))
        self.assertEqual(progress_fields(text).get("Waiting on Troy"), line)


class CarriedWaitTests(CarryCase):
    """A carried wait that names ``PR #<n>``, or neither a PR nor an issue (plan 4.1, C)."""

    def test_wait_on_a_pr_no_longer_open_is_dropped(self):
        """The #145 case: the merged release PR #30's ``W4`` text while ``next`` is ``tag``;
        and ``W3, PR #41`` with no PR open: dropped."""
        self.assertEqual(self.report_of(self.outs["#145"][0])["next"]["action"], "tag")
        for name in ("#145", "PR not open"):
            with self.subTest(case=name):
                self.assert_dropped(name)

    def test_wait_on_an_open_pr_is_kept(self):
        """Planted bug "the wait dropped while its PR is open": PR #44 is open, with no comment
        or with the escalation only: kept."""
        for name in ("PR open", "PR open, escalated"):
            with self.subTest(case=name):
                self.assert_kept(name)

    def test_answer_on_the_named_pr_drops_the_wait(self):
        """Planted bug "the heading missing from troy-mode's own", on a PR: PR #44's last
        troy-mode comment is the answer, also with Troy's comment after it: dropped."""
        for name in ("PR answered", "PR answered, then Troy"):
            with self.subTest(case=name):
                self.assert_dropped(name)

    def test_a_heading_after_the_answer_keeps_the_wait(self):
        """Planted bug "the wait dropped while its PR is open": a review after the answer is
        PR #44's last troy-mode comment: kept."""
        self.assert_kept("PR heading after the answer")

    def test_answer_on_another_open_pr_keeps_the_wait(self):
        """Planted bug "the answer ending a wait on another PR": PR #45 is answered, the text
        names PR #44, which is not: kept."""
        self.assert_kept("answer on another PR")

    def test_the_first_pr_named_decides(self):
        """Planted bug "the wait dropped while its PR is open": the first ``PR #<n>`` of the
        text counts; #41 first (not open) drops it, #44 first (open) keeps it."""
        self.assert_dropped("first named not open")
        self.assert_kept("first named open")

    def test_text_naming_neither_is_kept(self):
        """A rule question and an escalation posted only in chat name no PR and no issue:
        kept, as today."""
        for name in ("names neither", "chat only"):
            with self.subTest(case=name):
                self.assert_kept(name)


class IssueWaitTests(CarryCase):
    """A carried wait that names ``issue #<n>``, the escalation on a bug's issue (plan 4.1, C)."""

    def test_answer_on_the_issue_drops_the_wait(self):
        """Planted bug "the heading missing from troy-mode's own", on an issue: issue #12's
        last troy-mode comment is the answer, also with a note for a later feature after it:
        dropped."""
        for name in ("issue answered", "issue answered, then a note"):
            with self.subTest(case=name):
                self.assert_dropped(name)

    def test_unanswered_issue_keeps_the_wait(self):
        """The escalation alone, or ``Reply to Troy`` after the answer: kept."""
        for name in ("issue not answered", "issue heading after the answer"):
            with self.subTest(case=name):
                self.assert_kept(name)

    def test_unreadable_issues_keep_the_wait(self):
        """``gh issue list --state all`` and ``gh issue view`` fail: status goes on, kept."""
        self.assert_kept("issues unreadable")

    def test_answer_on_another_issue_keeps_the_wait(self):
        """Planted bug "the answer ending a wait on another PR", for issues: issue #13 is
        answered, the text names issue #12, which is not: kept."""
        self.assert_kept("answer on another issue")


class ClearTests(FlowCase):
    """``status --waiting ""`` still clears a carried wait (plan 4.1, C and change 3)."""

    def test_issue_wait_is_recorded_carried_and_cleared(self):
        """``--waiting "issue #12: Escalation: ..." --wait W8`` as the skill records it: the
        report and the file name it; a plain status carries it; ``--waiting ""`` clears it."""
        project = Project(BUG)
        fakes = Fakes(**issue_fakes(bug_issue(12, ESC_12)))
        first = self.report_of(project.status("--waiting", f"issue #12: Escalation: {T_DEPENDENCY}",
                                              "--wait", "W8", fakes=fakes))
        self.assertEqual((first["waiting_on_troy"], first.get("wait")), (ISSUE_LINE, "W8"))
        self.assertEqual(progress_fields(project.read(PROGRESS))["Waiting on Troy"], ISSUE_LINE)
        second = self.report_of(project.status(fakes=fakes))
        self.assertEqual((second["waiting_on_troy"], second.get("wait")), (ISSUE_LINE, "W8"))
        third = self.report_of(project.status("--waiting", "", fakes=fakes))
        self.assertEqual((third["waiting_on_troy"], third.get("wait", "missing")), (None, None))
        self.assertEqual(progress_fields(project.read(PROGRESS))["Waiting on Troy"], "Nothing")


# ---------------------------------------------------------------- retro

F02V2 = replace(F02, version="v0.2")
RETRO_STEPS = ([base_step(project_files((F01, F02V2)))] + stages(F01, 6)
               + [version_tests_step("v0.1"),
                  release_step("v0.1.0", accepted_plan_files("v0.1", ["F01"], ["v0.1.0"]))])
RETRO_NUMBERS = {item.subject: number for number, item in enumerate(RETRO_STEPS, start=1)}
FINDING = "1. R05: keep the doc comment as it is."
# Each PR's comments, as (body, minutes after 09:00 UTC) on its own day, and its merge time.
TIMELINE = {
    2: ([(review("Architect", 1, "approved"), 30), (escalation(T_DESIGN, "W6"), 60),
         (answer(T_DESIGN, WORDS), 90), (waiting(wait="W3"), 100), ("全按推荐", 160)], 200),
    3: ([(escalation(T_DEPENDENCY, "W8"), 0), (note_for("F02"), 20),
         (answer(T_DEPENDENCY), 45)], 150),
    4: ([(escalation(T_REFUSAL, "W7"), 0), (answer(T_REFUSAL, "Try once more.", FINDING), 60)],
        300),
    5: ([(escalation(T_REQUIREMENTS, "W6"), 60), (answer(T_REQUIREMENTS), 90),
         (review("Code Reviewer", 1, "changes-requested", "Naming: rename the test."), 180)],
        200),
}


def retro_merged(project: Project) -> list:
    """Every step as a merged PR, with its merge commit, opening, and merge times."""
    shas = subject_commits(project)
    found = []
    for item in RETRO_STEPS:
        number = RETRO_NUMBERS[item.subject]
        entry = merged_pr(number, item.subject, shas[item.subject])
        entry.update(createdAt=when(-60, number), mergedAt=when(TIMELINE.get(number,
                                                                            ([], 400))[1], number),
                     headRefName=f"troy-mode/pr-{number}")
        found.append(entry)
    return found


class RetroAnswerTests(FlowCase):
    """``retro``'s wait hours end at the answer, which is no wait itself (plan 4.1, D)."""

    @classmethod
    def setUpClass(cls):
        """One clone of v0.1.0's history, and ``retro --tag v0.1.0``."""
        project = Project(RETRO_STEPS)
        by_pr = {number: [timed(body, minutes, day=number) for body, minutes in bodies]
                 for number, (bodies, _) in TIMELINE.items()}
        fakes = Fakes(merged=retro_merged(project), comments=by_pr, labels=list(ALL_LABELS),
                      all_issues=[])
        cls.out = project.run("retro", "--tag", "v0.1.0", fakes=fakes)

    def report(self) -> dict:
        """The retro report, exit 0."""
        return self.report_of(self.out, 0, "retro")

    def wait(self, wait: str) -> dict:
        """One ID's entry of ``waits``."""
        waits = self.report().get("waits") or {}
        self.assertIn(wait, waits, waits)
        return waits[wait]

    def test_hours_end_at_the_answer(self):
        """Planted bug "the hours running to the next heading": W6 on #2 and #5 waited half an
        hour each, to the answer, not to the request (#2) or the review (#5) after it; W7 on #4
        one hour, to the answer, not to the merge."""
        self.assertEqual(self.wait("W6"), {"count": 2, "hours": 1.0, "prs": [2, 5]})
        self.assertEqual(self.wait("W7"), {"count": 1, "hours": 1.0, "prs": [4]})

    def test_a_note_for_a_later_feature_does_not_end_the_wait(self):
        """W8 on #3: the note for F02 after 20 minutes is skipped; the answer after 45 ends it."""
        self.assertEqual(self.wait("W8"), {"count": 1, "hours": 0.75, "prs": [3]})

    def test_a_request_after_the_answer_is_its_own_wait(self):
        """W3 on #2, from the request after the answer to Troy's reply: one hour."""
        self.assertEqual(self.wait("W3"), {"count": 1, "hours": 1.0, "prs": [2]})

    def test_the_answer_is_no_wait(self):
        """Only W3, W6, W7, and W8 waited, and nothing is unlisted."""
        report = self.report()
        self.assertEqual(sorted(report.get("waits") or {}), ["W3", "W6", "W7", "W8"])
        self.assertEqual(report.get("unlisted", "missing"), [])

    def test_the_answer_adds_no_group_or_evidence(self):
        """No group, evidence, or ungrouped finding comes from the answer, not even its
        ``R05:`` line."""
        report = self.report()
        groups = report.get("groups") or []
        self.assertNotIn("R05", [g.get("key") for g in groups])
        for group in groups:
            with self.subTest(group=group.get("key")):
                self.assertNotIn("Answer from Troy", str(group.get("key")))
                for item in group.get("evidence") or []:
                    self.assertFalse(str(item.get("heading")).startswith("Answer from Troy"),
                                     item)
        for item in report.get("ungrouped") or []:
            with self.subTest(ungrouped=item):
                self.assertFalse(str(item.get("heading")).startswith("Answer from Troy"))


# ---------------------------------------------------------------- text

F07_DESIGN = PLUGIN_ROOT / "docs/troy-mode/design/F07-entry-skill.md"


def read(path) -> str:
    """A file's text with LF line endings, or "" when it is missing."""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n") if path.is_file() else ""


class TextTests(unittest.TestCase):
    """The skill and F07 design 8.4 name the heading (plan 4.1, change 2 and 3; E)."""

    @classmethod
    def setUpClass(cls):
        """Cuts the sections out of the skill and the design."""
        body = split_skill(read(SKILL))[1]
        cls.comments = section(body, "### Comments")
        cls.escalation = section(body, "## Escalation")
        cls.design = section(read(F07_DESIGN), "### 8.4 Comments")

    def test_skill_comments_name_the_heading(self):
        """The skill's "### Comments" list names ``Answer from Troy: <trigger>``."""
        self.assertIn("Answer from Troy: <trigger>", self.comments)

    def test_skill_escalation_names_the_answer_and_the_records(self):
        """The skill's "## Escalation" names the answer's heading, the bug's issue wait as
        ``issue #<n>``, and ``--waiting ""`` for an escalation posted only in chat."""
        for text in ("Answer from Troy:", "issue #<n>", '--waiting ""'):
            with self.subTest(text=text):
                self.assertIn(text, self.escalation)

    def test_f07_design_lists_the_heading(self):
        """F07 design 8.4 lists ``Answer from Troy:``."""
        self.assertIn("Answer from Troy:", self.design)


if __name__ == "__main__":
    unittest.main()
