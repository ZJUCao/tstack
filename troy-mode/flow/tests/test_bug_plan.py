"""A bug's plan PR (R30, tstack #151) and who merges an architecture PR (tstack #145 fault 2).

Written from the plan after v0.2 (section 4.5, the S5 row of section 5.2, D300), tstack issue
#151 (R30's rule and its "How"), issue #145's fault 2, and the step S5 contract (contracts 1 to
6) before the code exists. When a bug's fix changes approved documents, TM5 says so (its third
outcome), the Architect plans every document and test change in one ``[docs]`` PR, the plan PR,
titled ``[docs] Change the architecture for B<n>`` or ``[docs] Change the documents for B<n>``;
AR4, IF2, TM1, AR2, IF3, AR3, and AR5 run in it with their plan sentences; TE2 is refused while
it is open and, once it merged, also changes the existing tests that it names; ``status`` gives
the plan PR before every other open PR and, after it merged, the bug's TE2 step with the title
of the bug's open issue; and ``merged_by`` is ``troy`` for a feature's or a bug's architecture
PR and ``f07`` for a P rule's and for a plan PR that changes only the documents.

Black-box, as F07's tests are: ``troy_flow.py brief`` and ``status`` run as subprocesses with
``--json`` on clones of ``flow_helpers``' seed project, and a fake ``gh`` on the ``PATH`` serves
the open PRs and the open bug issues and records each call. A GitHub origin is set up as
``test_notes`` does it: ``remote.origin.url`` names ``https://github.com/o/r`` and
``url.<bare origin>.insteadOf`` maps it back (step S5 contract 4).

Planted bugs of plan 5.2 (row S5) caught here:

- "TE2 allowed while the plan PR is open": ``OpenPlanTests.test_te2_with_the_pr_a_title_is_
  refused`` and ``test_te2_without_a_title_is_refused``.
- "troy for a P rule's PR": ``MergedByTests.test_open_prs_merged_by`` and
  ``test_continue_pr_merged_by`` (the P03 rows).
- "``next`` skipping the plan PR": ``PlanNextTests.test_plan_pr_comes_before_pr_a``,
  ``test_plan_pr_comes_before_every_other_open_pr``, and ``test_open_plan_pr_is_continued_by_
  ar4``.

Other slips these tests catch:

- the plan context allowing TE2 or DV3 (or any task but its seven):
  ``PlanContextTests.test_other_tasks_are_refused``;
- a plan title of another bug accepted: ``PlanContextTests.test_plan_title_of_another_bug_is_
  refused``;
- a lookalike title or another ``[docs]`` title taken as a plan title: ``PlanContextTests.
  test_other_docs_titles_keep_ar3_and_ar5`` and ``OpenPlanTests.test_te2_is_allowed_without_
  the_bugs_plan_pr`` (the lookalike row);
- a plan task given today's sentence, or a plan sentence missing its bug ID:
  ``PlanContextTests.test_task_sentences``;
- the TE2 plan sentence without a merged plan, for another bug's plan, or after the platform
  skip: ``MergedPlanTests``;
- ``troy`` for ``Change the documents``: ``MergedByTests`` (the B145 documents rows);
- TE2's gh call made off GitHub, for TM5, TM2, CR1, DV3, or a feature: ``OpenPlanTests.
  test_no_call_off_github`` and ``test_other_tasks_make_no_call``;
- a failing gh read as no plan PR: ``OpenPlanTests.test_failing_gh_stops_te2``;
- TM5's third outcome in another task's brief: ``TriageTests.test_other_bug_tasks_do_not_get_
  it``;
- the TE2 step taken before a lower bug's PR B, after the bug's PR A merged, or with another
  issue's title: ``PlanNextTests``.

On ``origin/main`` (``eb89d33``) these pass by design, because today's behavior already matches
the sources: ``OpenPlanTests.test_no_call_off_github`` and ``test_other_tasks_make_no_call``
(no brief calls ``gh pr list``); ``PlanContextTests.test_other_docs_titles_keep_ar3_and_ar5``,
``test_ar4_stays_refused_outside_the_plan_pr``, and ``test_fixed_bug_refuses_the_plan_title``;
``MergedPlanTests.test_no_sentence_without_the_bugs_plan``; ``TriageTests.test_other_bug_tasks_
do_not_get_it``; ``PlanNextTests.test_pr_a_merged_still_gets_dv3``, ``test_lower_bug_with_pr_a_
merged_comes_first``, ``test_fixed_bug_is_not_offered``, ``test_open_pr_comes_first``, and
``test_bugs_keep_their_shape``. Every other test fails there; in it the subtests of AR3 and AR5
in ``PlanContextTests`` (today's sentences, which a ``[docs]`` title on a bug already allows) and
of the P03 row in ``MergedByTests`` (``f07`` already) pass.

Step S6 (R27, the model fix, tstack #148) changes two sentences these tests pin, as its
contract 7 says: ``TM5_SENTENCE`` names the model fix and what a correct fix must do, and
``TE2_BASE`` is S5's base sentence, a space, and the model fix's sentence. On ``origin/main``
(``b498ad4``) ``TriageTests.test_tm5_names_the_third_outcome`` and ``MergedPlanTests``'s three
tests fail for that reason; ``MergedPlanTests.test_no_sentence_without_the_bugs_plan`` no longer
passes there by design.

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_bug_plan.py" -v
"""

import unittest
from typing import Optional

from flow_helpers import (
    ANY, F01, Fakes, FlowCase, Project, base_step, bug_step, bug_title, fake_status_runs, issue,
    parallel, pr, stage_pr, stages, step,
)
from stops_helpers import engine_module, task_field

CRASH = "Crash on empty history"
TABS = "Wrong count of tabs"
TOTAL = "Wrong total for two files"
ORIGIN_URL = "https://github.com/o/r"
BAD_GATEWAY = "HTTP 502: Bad Gateway (https://api.github.com/graphql)"
ROLE_OF = {"AR": "architect", "IF": "interface-designer", "TM": "test-manager",
           "DV": "developer", "TE": "test-engineer", "CR": "code-reviewer"}
B12_TEST = bug_title("B12", "test", CRASH)
B13_TEST = bug_title("B13", "test", TABS)
B12_DOCS = "[docs] Explain the empty history case"

# The platform-skip sentence that ends a code task's own sentences (F07 D69).
D69 = ("A test that the test plan runs only on another platform is skipped here, and "
       "troy-check code reports it under R09 or R10; CI checks it, so name it in your report "
       "and do not count it as a failure.")
# R25's sentence, which every review's Task holds after its own sentences (step S4).
R25 = ("List the work that you leave to a later PR under `Outside this PR:` after your findings, "
       "one line each with the change, the file and line or the section, and the role that makes "
       "it; never as a finding. For each follow-up that Input names as done by this PR, check "
       "that it is done; one that is not is a blocking finding.")

# Step S5 contract 1: TM5's sentence with its third outcome; step S6 contract 7 (tstack #148,
# R27) adds the model fix and the sentence on what a correct fix must do.
TM5_SENTENCE = (
    "triage the bug report in Input: a bug, for which the Test Engineer writes a reproduction "
    "test and a model fix; a bug whose fix changes approved documents, such as the "
    "architecture, an ADR, an interface design, or a test plan, for which the Architect plans "
    "every document and test change first in one documents PR (R30): name each document that "
    "changes; or a misunderstood requirement, which goes to the Product Manager as a change. "
    "Name the features it touches. For a bug, say what a correct fix must do, as the design "
    "says, and each choice that the design leaves open, so that the model fix and its reviews "
    "follow your triage (R27). Change no file.")
TM5_MARK = "one documents PR (R30)"

# Step S5 contract 3: the sentences of the plan context, each the whole base sentence.
PLAN_SENTENCES = {
    "AR4": ("plan every document and test change that the fix of bug {bug} in Input needs, in "
            "this PR (R30): when the architecture changes, write the ADR with the status "
            "Proposed and the change to docs/architecture.md and its mirror; list the design "
            "sections, the test plan cases, and the existing tests that change, each with its "
            "feature; and give Troy three options in the summary: fix now, keep the risk, or fix "
            "in a patch, with your recommendation. Write the summary for Troy from the "
            "summary-for-troy template in your report's For Troy field."),
    "IF2": ("update the interface design of each feature that the Architect's plan for bug {bug} "
            "in Input names, in the feature's design.md and its mirror, only in the sections that "
            "the plan lists."),
    "AR2": ("review the design changes of this PR for bug {bug} against the Architect's plan in "
            "Input, and fill section 4 of each changed design in both languages. Change nothing "
            "else in the designs or their mirrors."),
    "TM1": ("update the test plan of each feature that the Architect's plan for bug {bug} in "
            "Input names, in the feature's test-plan.md and its mirror: change the cases that the "
            "plan lists, and add a case for each changed design section that has none."),
    "IF3": ("answer the Test Manager's question in Input from the designs that the plan of bug "
            "{bug} changes in this PR."),
    # AR3 and AR5 keep today's sentences.
    "AR3": ("review the new dependency that Input names, for {bug}: its license, maintenance, "
            "size, security record, and the option of no dependency. Report escalate with a "
            "recommendation, because Troy decides. When Input says that Troy accepted it, add it "
            "to the architecture's dependency table with an ADR, in both languages."),
    "AR5": "answer the question in Input from the architecture, for {bug}.",
}
PLAN_TASKS = ("AR4", "IF2", "TM1", "AR2", "IF3", "AR3", "AR5")
# Tasks the plan PR refuses (contract 3 names TE2, TM2, CR1, DV3, TM5, AR8, TE3 among them).
NOT_PLAN_TASKS = ("TE2", "TM2", "CR1", "DV3", "TM5", "AR8", "TE3", "TM4", "TE1", "IF1", "DV2",
                  "AR6")

# Step S5 contract 4: TE2's one gh call and its problems.
PR_LIST_ARGS = ["pr", "list", "--state", "open", "--limit", "100", "--json", "number,title"]
OPEN_PLAN = "{bug}'s plan PR #{number} is open: TE2 writes PR A after it merges (R30)."
GH_START = "the open PRs could not be read from GitHub:"
GH_END = "Run brief again once gh works."

# Step S5 contract 5: TE2's base sentence and its sentence after a merged plan. Step S6
# contract 7 (tstack #148, R27) puts the model fix's sentence after S5's base sentence, before
# the plan's sentence.
TE2_BASE = ("write a test named with {bug} that reproduces the bug in Input and fails on the "
            "current code for the reported reason. Then fix the bug in a copy of the project "
            "outside the repository, as the design and the Test Manager's triage say, changing "
            "only files that a fix PR may change, and save the fix as reports/model-fix.patch, "
            "a patch from the project's root that `git apply` takes; <copy> in your checks is "
            "that copy. With the fix, every test of {bug} passes, and every other test that "
            "must pass still passes (R27). The model fix never merges: the Developer writes the "
            "fix in PR B.")
TE2_PLAN = ("Also change the existing tests that the merged plan of {bug} names, as its "
            "documents now say (R30).")

# Step S5 contract 6: the note when several troy-mode PRs are open (today's wording).
MANY_OPEN = ("{count} troy-mode PRs are open; PR #{number} comes first. troy-mode works on one PR "
             "at a time.")


def plan_title(bug: str, architecture: bool = False) -> str:
    """A bug's plan PR title (step S5 contract 2): architecture or documents."""
    return f"[docs] Change the {'architecture' if architecture else 'documents'} for {bug}"


def plan_branch(bug: str) -> str:
    """A plan PR's branch, ``troy-mode/b<n>-plan`` (contract 2)."""
    return f"troy-mode/{bug.lower()}-plan"


def plan_step(bug: str, architecture: bool = False, number: Optional[int] = None):
    """A merged plan PR: an ADR file, with a rebase subject or, with ``number``, a squash one."""
    subject = plan_title(bug, architecture) + (f" (#{number})" if number is not None else "")
    return step(subject, {f"docs/adr/ADR-0002-{bug.lower()}.md": f"# ADR-0002: the fix of {bug}\n"})


def plan_pr(number: int, bug: str, architecture: bool = False) -> dict:
    """An open plan PR on its branch."""
    return pr(number, plan_title(bug, architecture), plan_branch(bug))


def card_suffix(task: str) -> str:
    """The text that a task's card sentences add at the end of its Task field."""
    cards = engine_module("cards")
    return "".join(" " + cards.sentence(row) for row in cards.rows_for(task))


# ------------------------------------------------------------------ clones

STEP_A = [base_step(), *stages(F01, 3)]                       # B12 at step A, F01 at stage 4
STEP_B = STEP_A + [bug_step("B12", "test", CRASH)]            # B12's PR A merged
HISTORIES = {
    "stepA": STEP_A,
    "stepB": STEP_B,
    "fixed": STEP_B + [bug_step("B12", "fix", CRASH)],
    "planned": STEP_A + [plan_step("B12")],
    "planned squash": STEP_A + [plan_step("B12", architecture=True, number=31)],
    "other plan": STEP_A + [plan_step("B13")],
}
GITHUB = {"gh stepA": "stepA", "gh stepB": "stepB"}
_PROJECTS: dict = {}


def on_github(project: Project) -> Project:
    """Sets ``remote.origin.url`` to GitHub and maps it back to the bare origin (contract 4)."""
    project.git("config", "remote.origin.url", ORIGIN_URL)
    project.git("config", f"url.{project.origin.as_posix()}.insteadOf", ORIGIN_URL)
    return project


def shared(name: str) -> Project:
    """A clone shared by the tests that only read it, built on first use.

    Args:
        name: A key of ``HISTORIES`` (a clone whose origin is the local bare folder), or of
            ``GITHUB`` (the same history on a clone whose configured origin is on GitHub).

    Returns:
        The clone. Tests must not change it.
    """
    if name not in _PROJECTS:
        if name in GITHUB:
            _PROJECTS[name] = on_github(Project(HISTORIES[GITHUB[name]]))
        else:
            _PROJECTS[name] = Project(HISTORIES[name])
    return _PROJECTS[name]


def brief(case):
    """Runs ``brief --task <task> --item <item> [--title <title>] --json``.

    Args:
        case: ``(clone name, item, title or None, task)`` and, optionally, the fakes; without
            them gh fails on every call.

    Returns:
        The outcome.
    """
    name, item, title, task = case[:4]
    fakes = case[4] if len(case) > 4 else None
    args = ["brief", "--task", task, "--item", item] + (["--title", title] if title else [])
    return shared(name).run(*args, fakes=fakes)


def run_briefs(cases) -> list:
    """Runs several briefs side by side; builds the clones first."""
    parallel(shared, sorted({case[0] for case in cases}))
    return parallel(brief, list(cases))


class BriefCase(FlowCase):
    """Reads a brief's Task field. It has no tests of its own."""

    def task_of(self, out) -> str:
        """The Task field of a brief with exit 0."""
        return task_field(self.report_of(out, 0, "brief")["prompt"])

    def assert_refused(self, out, problem: Optional[str] = None) -> dict:
        """Exit 1, no prompt, and, when given, exactly the one problem."""
        report = self.report_of(out, 1, "brief")
        self.assertFalse(report.get("prompt"), out.describe())
        if problem is None:
            self.assertNotEqual(report["problems"], [])
        else:
            self.assertEqual(report["problems"], [problem])
        return report


# ------------------------------------------------------------------ contract 1

class TriageTests(BriefCase):
    """TM5's third outcome (step S5 contract 1; issue #151 How 1)."""

    @classmethod
    def setUpClass(cls):
        """TM5 at step A, and the other tasks of B12's PRs."""
        cls.cases = {
            "TM5": ("stepA", "B12", None, "TM5"),
            "TE2": ("stepA", "B12", B12_TEST, "TE2"),
            "TM2": ("stepA", "B12", B12_TEST, "TM2"),
            "CR1": ("stepA", "B12", B12_TEST, "CR1"),
            "DV3": ("stepB", "B12", None, "DV3"),
            "TM4": ("stepB", "B12", None, "TM4"),
        }
        cls.outs = dict(zip(cls.cases, run_briefs(cls.cases.values())))

    def test_tm5_names_the_third_outcome(self):
        """TM5's Task starts with the contract's sentence: a bug, a bug whose fix changes
        approved documents (the Architect's one documents PR, R30), or a misunderstood
        requirement."""
        field = self.task_of(self.outs["TM5"])
        self.assertTrue(field.startswith(f"TM5, {TM5_SENTENCE}"), field)

    def test_other_bug_tasks_do_not_get_it(self):
        """Only TM5's brief changes: TE2, TM2, CR1, DV3, and TM4 on B12 name no documents PR."""
        for name in ("TE2", "TM2", "CR1", "DV3", "TM4"):
            with self.subTest(task=name):
                field = self.task_of(self.outs[name])
                self.assertNotIn(TM5_MARK, field)
                self.assertNotIn("misunderstood requirement", field)


# ------------------------------------------------------------------ contract 3

def other_docs_titles() -> dict:
    """``[docs]`` titles on B12 that are no plan title of B12 (contract 2: the exact form)."""
    return {
        "another [docs] title": B12_DOCS,
        "two bugs": "[docs] Change the documents for B12 and B13",
        "docs, not documents": "[docs] Change the docs for B12",
        "a bug ID with a leading zero": "[docs] Change the architecture for B012",
        "a feature's architecture": "[docs] Change the architecture for F12",
    }


class PlanContextTests(BriefCase):
    """Brief in the plan PR (step S5 contract 3; plan 4.5, "The engine"; issue #151 How 2, 3)."""

    @classmethod
    def setUpClass(cls):
        """Every plan task with both plan titles at step A and with the architecture title at
        step B; the refused tasks; a plan title of another bug; other [docs] titles; AR4 outside
        the plan PR; and a fixed bug."""
        cls.contexts = {
            "step A, documents": ("stepA", plan_title("B12")),
            "step A, architecture": ("stepA", plan_title("B12", True)),
            "step B, architecture": ("stepB", plan_title("B12", True)),
        }
        jobs = {}
        for label, (clone, title) in cls.contexts.items():
            for task in PLAN_TASKS:
                jobs[("allowed", label, task)] = (clone, "B12", title, task)
        for label in ("step A, documents", "step B, architecture"):
            clone, title = cls.contexts[label]
            for task in NOT_PLAN_TASKS:
                jobs[("refused", label, task)] = (clone, "B12", title, task)
        for clone in ("stepA", "stepB"):
            for title in (plan_title("B13"), plan_title("B13", True)):
                for task in ("AR4", "AR5"):
                    jobs[("other bug", clone, title, task)] = (clone, "B12", title, task)
        for label, title in other_docs_titles().items():
            tasks = PLAN_TASKS if label == "another [docs] title" else ("AR4", "AR5")
            for task in tasks:
                jobs[("other docs", label, task)] = ("stepA", "B12", title, task)
        jobs[("outside", "no title")] = ("stepA", "B12", None, "AR4")
        jobs[("outside", "PR A title")] = ("stepA", "B12", B12_TEST, "AR4")
        jobs[("fixed",)] = ("fixed", "B12", plan_title("B12"), "AR4")
        cls.outs = dict(zip(jobs, run_briefs(jobs.values())))

    def each_allowed(self, check) -> None:
        """Calls ``check(title, task, outcome)`` for every allowed run, each in its own subtest."""
        for label, (_, title) in self.contexts.items():
            for task in PLAN_TASKS:
                with self.subTest(context=label, task=task):
                    check(title, task, self.outs[("allowed", label, task)])

    def test_plan_tasks_get_a_brief(self):
        """AR4, IF2, TM1, AR2, IF3, AR3, and AR5: exit 0, ok, the plan title, stage null, the
        task's role, and ``Item: B12, <title>``."""
        def check(title, task, out):
            """Asserts the report's keys and the Item line."""
            report = self.report_of(out, 0, "brief")
            role = ROLE_OF[task[:2]]
            self.assertEqual((report["task"], report["item"], report["title"], report["stage"],
                              report["role"]), (task, "B12", title, None, role))
            self.assertEqual(report["agent"], {"subagent_type": f"tstack:troy-{role}"})
            self.assertIn(f"\nItem: B12, {title}\n", report["prompt"])
        self.each_allowed(check)

    def test_task_sentences(self):
        """Each plan task's Task field is its contract sentence for B12; AR2's is followed by
        R25's sentence and AR2's card sentence, as everywhere; AR3 and AR5 keep today's."""
        def check(title, task, out):
            """Asserts the whole Task field."""
            want = f"{task}, " + PLAN_SENTENCES[task].format(bug="B12")
            if task == "AR2":
                want += f" {R25}{card_suffix('AR2')}"
            self.assertEqual(self.task_of(out), want)
        self.each_allowed(check)

    def test_other_tasks_are_refused(self):
        """Any other task, such as TE2, DV3, or TM5: exit 1 with exactly ``<TASK> does not belong
        to the plan PR of bug B12.``"""
        for label in ("step A, documents", "step B, architecture"):
            for task in NOT_PLAN_TASKS:
                with self.subTest(context=label, task=task):
                    self.assert_refused(self.outs[("refused", label, task)],
                                        f"{task} does not belong to the plan PR of bug B12.")

    def test_plan_title_of_another_bug_is_refused(self):
        """``--item B12`` with B13's plan title, at step A and step B, for AR4 and AR5: exit 1
        with ``--title '<title>' does not fit bug B12.``"""
        for clone in ("stepA", "stepB"):
            for title in (plan_title("B13"), plan_title("B13", True)):
                for task in ("AR4", "AR5"):
                    with self.subTest(clone=clone, title=title, task=task):
                        report = self.assert_refused(self.outs[("other bug", clone, title, task)])
                        self.assertIn(f"--title {title!r} does not fit bug B12.",
                                      report["problems"])

    def test_other_docs_titles_keep_ar3_and_ar5(self):
        """Another ``[docs]`` title on B12, or a title that is not exactly a plan title of B12,
        allows AR3 and AR5 only, as today: AR4, IF2, TM1, AR2, and IF3 are refused."""
        for label in other_docs_titles():
            tasks = PLAN_TASKS if label == "another [docs] title" else ("AR4", "AR5")
            for task in tasks:
                with self.subTest(title=label, task=task):
                    out = self.outs[("other docs", label, task)]
                    if task in ("AR3", "AR5"):
                        self.report_of(out, 0, "brief")
                    else:
                        self.assert_refused(out)

    def test_ar4_stays_refused_outside_the_plan_pr(self):
        """AR4 on a bug without a title, or with PR A's title, is refused as today."""
        for label in ("no title", "PR A title"):
            with self.subTest(case=label):
                self.assert_refused(self.outs[("outside", label)])

    def test_fixed_bug_refuses_the_plan_title(self):
        """A fixed bug (``[B12 B/B fix]`` merged) gets no plan brief: the context needs a bug
        that is not fixed."""
        self.assert_refused(self.outs[("fixed",)])


# ------------------------------------------------------------------ contract 4

class OpenPlanTests(BriefCase):
    """TE2 while the plan PR is open (step S5 contract 4; plan 4.5; issue #151 "The engine")."""

    @classmethod
    def setUpClass(cls):
        """Briefs on GitHub clones and on a local twin, each case with its own fakes."""
        open_plan = [pr(30, B12_TEST, "troy-mode/b12-test"), plan_pr(31, "B12")]
        cls.cases = {
            "PR A title": ("gh stepA", "B12", B12_TEST, "TE2", Fakes(open_plan)),
            "PR A title, architecture plan": ("gh stepA", "B12", B12_TEST, "TE2",
                                              Fakes([plan_pr(33, "B12", True)])),
            "no title": ("gh stepA", "B12", None, "TE2", Fakes(open_plan)),
            "another bug's plan": ("gh stepA", "B12", B12_TEST, "TE2",
                                   Fakes([plan_pr(31, "B13"), plan_pr(32, "B13", True)])),
            "no plan PR": ("gh stepA", "B12", B12_TEST, "TE2",
                           Fakes([pr(30, B12_TEST, "troy-mode/b12-test"),
                                  stage_pr(29, F01, 4)])),
            "a lookalike title": ("gh stepA", "B12", B12_TEST, "TE2",
                                  Fakes([pr(31, "[docs] Change the documents for B12 and B13",
                                            "troy-mode/b12-plan")])),
            "gh fails": ("gh stepA", "B12", B12_TEST, "TE2",
                         Fakes(open_plan,
                               fail_on=[(["pr", "list", "--state", "open"], BAD_GATEWAY)])),
            "not on GitHub": ("stepA", "B12", B12_TEST, "TE2", Fakes(open_plan)),
            "TM5": ("gh stepA", "B12", None, "TM5", Fakes(open_plan)),
            "TM2": ("gh stepA", "B12", B12_TEST, "TM2", Fakes(open_plan)),
            "CR1": ("gh stepA", "B12", B12_TEST, "CR1", Fakes(open_plan)),
            "DV3": ("gh stepB", "B12", None, "DV3", Fakes(open_plan)),
            "a feature's TE1": ("gh stepA", "F01", None, "TE1", Fakes(open_plan)),
        }
        cls.outs = dict(zip(cls.cases, run_briefs(cls.cases.values())))

    def calls(self, name: str) -> list:
        """The gh argument lists of one case."""
        return self.cases[name][4].gh_argvs()

    def test_te2_with_the_pr_a_title_is_refused(self):
        """Planted bug "TE2 allowed while the plan PR is open": on GitHub, B12's open plan PR,
        documents or architecture, stops TE2 with exactly the contract's problem, after one
        ``gh pr list`` call."""
        for name, number in (("PR A title", 31), ("PR A title, architecture plan", 33)):
            with self.subTest(case=name):
                self.assert_refused(self.outs[name], OPEN_PLAN.format(bug="B12", number=number))
                self.assertEqual(self.calls(name), [PR_LIST_ARGS])

    def test_te2_without_a_title_is_refused(self):
        """TE2 with no title makes the same call, and the plan PR's problem is among its
        problems."""
        report = self.assert_refused(self.outs["no title"])
        self.assertIn(OPEN_PLAN.format(bug="B12", number=31), report["problems"])
        self.assertEqual(self.calls("no title"), [PR_LIST_ARGS])

    def test_te2_is_allowed_without_the_bugs_plan_pr(self):
        """Another bug's plan PRs, no plan PR, or a title that is not exactly a plan title:
        TE2 gets its brief as today, after the one call."""
        for name in ("another bug's plan", "no plan PR", "a lookalike title"):
            with self.subTest(case=name):
                report = self.report_of(self.outs[name], 0, "brief")
                self.assertEqual(report["title"], B12_TEST)
                self.assertEqual(self.calls(name), [PR_LIST_ARGS])

    def test_failing_gh_stops_te2(self):
        """gh fails: exit 1 with one problem that starts ``the open PRs could not be read from
        GitHub:`` and ends ``Run brief again once gh works.``"""
        report = self.assert_refused(self.outs["gh fails"])
        self.assertEqual(len(report["problems"]), 1, report["problems"])
        self.assertTrue(report["problems"][0].startswith(GH_START), report["problems"])
        self.assertTrue(report["problems"][0].endswith(GH_END), report["problems"])
        self.assertEqual(self.calls("gh fails"), [PR_LIST_ARGS])

    def test_no_call_off_github(self):
        """An origin that is not on GitHub: no gh call at all, and TE2 is allowed even with
        B12's plan PR in the fake's list."""
        report = self.report_of(self.outs["not on GitHub"], 0, "brief")
        self.assertEqual(report["title"], B12_TEST)
        self.assertEqual(self.calls("not on GitHub"), [])

    def test_other_tasks_make_no_call(self):
        """TM5, TM2, CR1, and DV3 on B12, and a feature's TE1, make no ``pr list`` call on
        GitHub and get their briefs as today."""
        for name in ("TM5", "TM2", "CR1", "DV3", "a feature's TE1"):
            with self.subTest(case=name):
                self.report_of(self.outs[name], 0, "brief")
                self.assertEqual([argv for argv in self.calls(name) if argv[:2] == ["pr", "list"]],
                                 [])


# ------------------------------------------------------------------ contract 5

class MergedPlanTests(BriefCase):
    """TE2 after the plan merged (step S5 contract 5; issue #151 How 5)."""

    @classmethod
    def setUpClass(cls):
        """TE2 with PR A's title after B12's plan, after its squashed architecture plan, after
        B13's plan only, and with no plan; and TE2 of B13 after B13's plan."""
        cls.cases = {
            "documents plan": ("planned", "B12", B12_TEST, "TE2"),
            "squashed architecture plan": ("planned squash", "B12", B12_TEST, "TE2"),
            "another bug's plan": ("other plan", "B12", B12_TEST, "TE2"),
            "no plan": ("stepA", "B12", B12_TEST, "TE2"),
            "B13 after its plan": ("other plan", "B13", B13_TEST, "TE2"),
        }
        cls.outs = dict(zip(cls.cases, run_briefs(cls.cases.values())))

    def test_sentence_follows_the_base_sentence(self):
        """B12's plan merged, as a rebase or a squash subject: the Task is the base sentence,
        the contract's sentence, then the platform skip."""
        for name in ("documents plan", "squashed architecture plan"):
            with self.subTest(case=name):
                self.assertEqual(self.task_of(self.outs[name]),
                                 f"TE2, {TE2_BASE.format(bug='B12')} "
                                 f"{TE2_PLAN.format(bug='B12')} {D69}")

    def test_sentence_names_the_items_own_plan(self):
        """B13's TE2 after B13's plan names B13."""
        self.assertEqual(self.task_of(self.outs["B13 after its plan"]),
                         f"TE2, {TE2_BASE.format(bug='B13')} {TE2_PLAN.format(bug='B13')} {D69}")

    def test_no_sentence_without_the_bugs_plan(self):
        """Only B13's plan merged, or no plan: B12's TE2 is as today."""
        for name in ("another bug's plan", "no plan"):
            with self.subTest(case=name):
                self.assertEqual(self.task_of(self.outs[name]),
                                 f"TE2, {TE2_BASE.format(bug='B12')} {D69}")


# ------------------------------------------------------------------ contract 6

ARCH_F12 = "[docs] Change the architecture for F12"
ARCH_B145 = "[docs] Change the architecture for B145"
ARCH_P03 = "[docs] Change the architecture for P03"
DOCS_B145 = "[docs] Change the documents for B145"
# (number, title, branch, merged_by, item, task); ANY where the contract names no value.
MERGED_BY = [
    (21, ARCH_F12, "troy-mode/f12-architecture", "troy", ANY, ANY),
    (22, ARCH_B145, "troy-mode/b145-plan", "troy", "B145", "AR4"),
    (23, ARCH_P03, "troy-mode/p03-architecture", "f07", ANY, ANY),
    (24, DOCS_B145, "troy-mode/b145-plan", "f07", "B145", "AR4"),
]


class MergedByTests(FlowCase):
    """``merged_by`` of architecture and plan PRs (step S5 contract 6; D300; #145 fault 2)."""

    @classmethod
    def setUpClass(cls):
        """One status run with the four PRs open, and one run with each alone."""
        steps = [base_step(), *stages(F01, 2)]
        prs = {number: pr(number, title, branch) for number, title, branch, *_ in MERGED_BY}
        cases = {"all": (steps, {"prs": list(prs.values())})}
        cases.update({f"alone {n}": (steps, {"prs": [prs[n]]}) for n in prs})
        cls.outs = {name: found[0] for name, found in fake_status_runs(cases).items()}

    def test_open_prs_merged_by(self):
        """Troy merges a feature's or a bug's architecture PR; troy-mode a P rule's, which Troy
        approved in its proposal, and a plan PR that changes only the documents."""
        report = self.report_of(self.outs["all"], 0, "status")
        found = {p["number"]: p["merged_by"] for p in report["open_prs"]}
        self.assertEqual(found, {n: by for n, _, _, by, _, _ in MERGED_BY})

    def test_continue_pr_merged_by(self):
        """Each PR alone is continued with the same ``merged_by``; a plan PR by AR4 for B145."""
        for number, title, branch, by, item, task in MERGED_BY:
            with self.subTest(pr=title):
                report = self.report_of(self.outs[f"alone {number}"], 0, "status")
                self.assert_next(report, action="continue-pr", pr=number, title=title,
                                 branch=branch, merged_by=by, item=item, task=task, stage=ANY,
                                 issue=ANY)


class PlanNextTests(FlowCase):
    """The plan PR and the TE2 step in ``status`` (step S5 contract 6; plan 4.5)."""

    @classmethod
    def setUpClass(cls):
        """Runs status on one clone per case, side by side, with the bug issues in the fakes."""
        issues = [issue(12, CRASH), issue(13, TABS)]
        plan = plan_step("B12")
        cases = {
            "plan PR alone": (STEP_A, {"prs": [plan_pr(31, "B12")], "issues": issues}),
            "architecture plan PR alone": (STEP_A, {"prs": [plan_pr(32, "B12", True)],
                                                    "issues": issues}),
            "plan PR and PR A": (STEP_A, {"prs": [pr(30, B12_TEST, "troy-mode/b12-test"),
                                                  plan_pr(31, "B12")], "issues": issues}),
            "plan PR last": (STEP_A, {"prs": [
                stage_pr(5, F01, 4), pr(8, "[docs] Add cases to the F01 test plan",
                                        "troy-mode/f01-docs"),
                pr(9, "[F01 test-fix] Wrong count in F01-T01", "troy-mode/f01-test-fix"),
                pr(30, B12_TEST, "troy-mode/b12-test"), plan_pr(40, "B12", True)],
                "issues": issues}),
            "after the plan": (STEP_A + [plan], {"issues": issues}),
            "after the squashed plan": (STEP_A + [plan_step("B12", True, 31)],
                                        {"issues": issues}),
            "after the plan, no issue": (STEP_A + [plan], {"issues": [issue(13, TABS)]}),
            "after another bug's plan": (STEP_A + [plan_step("B13")], {"issues": issues}),
            "after the plan, PR A merged": (STEP_A + [plan, bug_step("B12", "test", CRASH)],
                                            {"issues": issues}),
            "after the plan, fixed": (STEP_A + [plan, bug_step("B12", "test", CRASH),
                                                bug_step("B12", "fix", CRASH)],
                                      {"issues": issues}),
            "lower bug's PR B first": (STEP_A + [plan, bug_step("B9", "test", TOTAL)],
                                       {"issues": issues}),
            "higher bug's PR B later": (STEP_A + [bug_step("B20", "test", TOTAL), plan],
                                        {"issues": issues}),
            "open PR first": (STEP_A + [plan], {"prs": [stage_pr(7, F01, 4)], "issues": issues}),
        }
        cls.outs = {name: found[0] for name, found in fake_status_runs(cases).items()}

    def report(self, name: str) -> dict:
        """One case's status report, with exit 0."""
        return self.report_of(self.outs[name], 0, "status")

    def test_open_plan_pr_is_continued_by_ar4(self):
        """Planted bug "``next`` skipping the plan PR": an open plan PR is continued by AR4 for
        B12, with its merged_by."""
        for name, number, title, by in (
                ("plan PR alone", 31, plan_title("B12"), "f07"),
                ("architecture plan PR alone", 32, plan_title("B12", True), "troy")):
            with self.subTest(case=name):
                self.assert_next(self.report(name), action="continue-pr", pr=number, item="B12",
                                 task="AR4", title=title, branch=plan_branch("B12"),
                                 merged_by=by)

    def test_plan_pr_comes_before_pr_a(self):
        """Planted bug "``next`` skipping the plan PR": B12's PR A #30 and plan PR #31 open: the
        plan PR goes first, with today's note."""
        report = self.report("plan PR and PR A")
        self.assert_next(report, action="continue-pr", pr=31, item="B12", task="AR4",
                         title=plan_title("B12"), branch=plan_branch("B12"), merged_by="f07")
        self.assertIn(MANY_OPEN.format(count=2, number=31), report["notes"])

    def test_plan_pr_comes_before_every_other_open_pr(self):
        """A stage PR, two side PRs, and PR A, all with lower numbers: the plan PR #40 first."""
        report = self.report("plan PR last")
        self.assert_next(report, action="continue-pr", pr=40, item="B12", task="AR4",
                         title=plan_title("B12", True), branch=plan_branch("B12"),
                         merged_by="troy")
        self.assertIn(MANY_OPEN.format(count=5, number=40), report["notes"])

    def test_te2_after_the_plan_merged(self):
        """B12's plan merged, as a rebase or a squash subject, no PR A, no open PR: ``bug`` with
        TE2, PR A's branch, and the title from open bug issue #12, before F01's next stage."""
        for name in ("after the plan", "after the squashed plan"):
            with self.subTest(case=name):
                self.assert_next(self.report(name), action="bug", item="B12", task="TE2",
                                 title=bug_title("B12", "test", CRASH),
                                 branch="troy-mode/b12-test", merged_by="f07")

    def test_title_is_null_without_the_issue(self):
        """Issue #12 is not among the open bug issues: the TE2 step's title is null."""
        self.assert_next(self.report("after the plan, no issue"), action="bug", item="B12",
                         task="TE2", title=None, branch="troy-mode/b12-test", merged_by="f07")

    def test_te2_step_is_the_bugs_own(self):
        """Only B13's plan merged: the TE2 step is B13's, with issue #13's title."""
        self.assert_next(self.report("after another bug's plan"), action="bug", item="B13",
                         task="TE2", title=bug_title("B13", "test", TABS),
                         branch="troy-mode/b13-test", merged_by="f07")

    def test_pr_a_merged_still_gets_dv3(self):
        """The plan and PR A merged: PR B by DV3, as today."""
        self.assert_next(self.report("after the plan, PR A merged"), action="bug", item="B12",
                         task="DV3", title=bug_title("B12", "fix", CRASH),
                         branch="troy-mode/b12-fix", merged_by="f07")

    def test_fixed_bug_is_not_offered(self):
        """The plan, PR A, and PR B merged: F01's next stage."""
        self.assert_next(self.report("after the plan, fixed"), action="stage", item="F01",
                         stage=4, task="TE1", title=F01.title(4), branch=F01.branch(4),
                         merged_by="f07")

    def test_lower_bug_with_pr_a_merged_comes_first(self):
        """Bugs are taken by number: B9's PR B before B12's TE2."""
        self.assert_next(self.report("lower bug's PR B first"), action="bug", item="B9",
                         task="DV3", title=bug_title("B9", "fix", TOTAL),
                         branch="troy-mode/b9-fix", merged_by="f07")

    def test_te2_comes_before_a_higher_bugs_pr_b(self):
        """B12's TE2 before B20's PR B: the step sits where PR B's does, by bug number."""
        self.assert_next(self.report("higher bug's PR B later"), action="bug", item="B12",
                         task="TE2", title=bug_title("B12", "test", CRASH),
                         branch="troy-mode/b12-test", merged_by="f07")

    def test_open_pr_comes_first(self):
        """An open troy-mode PR is continued before the TE2 step."""
        self.assert_next(self.report("open PR first"), action="continue-pr", pr=7, item="F01",
                         stage=4, task="TE1", title=F01.title(4), branch=F01.branch(4),
                         merged_by="f07")

    def test_bugs_keep_their_shape(self):
        """``bugs`` has no new key: each entry has id, summary, test_merged, and fixed."""
        for name in self.outs:
            with self.subTest(case=name):
                for bug in self.report(name)["bugs"]:
                    self.assertEqual(set(bug), {"id", "summary", "test_merged", "fixed"})


if __name__ == "__main__":
    unittest.main()
