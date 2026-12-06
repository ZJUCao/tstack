"""The model fix in the briefs (R27; step S6 contracts 7 and 8; tstack #148).

Written from the step S6 contract (contracts 7 and 8), tstack issue #148 (R27's rule and its
"How"), and the plan after v0.2 (section 4.6, section 5.2's row S6, D297) before the code
exists. In a bug's PR A (``[B<n> A/B test] ...``) TE2 also writes the model fix, outside the
repository, as ``reports/model-fix.patch``; TM2 and CR1 apply it and judge it; TM5's triage says
what a correct fix must do. The engine adds fixed sentences, word for word the contract's, to
those Task fields: TE2's own sentence becomes today's sentence, a space, and ``MODEL_FIX_TE2``;
``MODEL_FIX_REVIEW`` follows TM2's and CR1's own sentence there, before every sentence that
follows today; and TM5's sentence becomes the contract's. The checks of TE2, TM2, and CR1 in PR
A gain one model run, right before the ``troy-check code`` line, and that line gains
``--model-fix reports/model-fix.patch --model-junit reports/model-junit.xml`` at its end. With
R26's selection the model run takes the PR's selection, and ``main_checks`` keep the full model
run. No other task, title, or context changes.

Fixtures. Black-box, as F07's brief tests are: ``troy_flow.py brief ... --json`` runs as a
subprocess, and the tests read its report and prompt. The Python briefs run on
``stops_helpers.brief_project()`` (features at every stage, B12 at step B, B13 at step A, and
v0.1); the C/C++ briefs on a clone with F01 at stage 5, B12 at step B, and B13 at step A; the
slow-suite briefs on clones of both whose ``reports/junit.xml`` took 161.9 seconds, as
``test_slow_suite`` writes it, and whose branch adds one test file of B13, so the selection
needs quoting. The run prefix of the model run is read from the brief's own ``troy-check`` line,
and the selection from the brief's own run of the PR's tests, so these tests pin only what
contract 8 fixes. The card sentences that end a Task come from this repository's
``troyflow.cards``.

Planted bug of plan 5.2 (row S6) caught here:

- "the sentence in PR B's brief": ``OtherBriefTests.test_pr_b_gets_no_model_fix`` (CR1 and DV3
  in PR B, with and without its title), and ``CppChecksTests.test_pr_b_checks_are_unchanged``.

Other slips these tests catch:

- the review sentence after CR1's risk sentence or the platform skip, or missing from TM2:
  ``TaskSentenceTests.test_tm2_task`` and ``test_cr1_task``;
- TE2's sentence with ``{item}`` unfilled or after the platform skip: ``TaskSentenceTests.
  test_te2_task``;
- the review sentence in a bug's test-fix PR, a feature's or a version's TM2 or CR1, or a plan
  PR: ``OtherBriefTests.test_no_other_task_names_the_model_fix``;
- the model run after the ``troy-check`` line, twice, or for another title or task:
  ``PythonChecksTests``, ``CppChecksTests``, and ``OtherBriefTests.test_no_other_check_runs_
  the_model_fix``;
- the model run without the role's selection, or ``main_checks`` without the model run:
  ``SlowSuiteTests``.

On ``origin/main`` (``b498ad4``) the three tests of ``OtherBriefTests`` and
``CppChecksTests.test_pr_b_checks_are_unchanged`` pass by design, because no brief names the
model fix yet, and so does ``PythonChecksTests.test_troy_check_keeps_both_reports``, because
troy-check reads both reports today; every other test fails there, because no brief holds the
new sentences or the model run.

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_model_fix_brief.py" -v
"""

import unittest
from typing import Optional

from flow_helpers import (
    F01, Fakes, FlowCase, Project, base_files, base_step, bug_step, option_value, pack_words,
    parallel, stages, troy_check_step, write_file,
)
from stops_helpers import (
    BUG_A, BUG_TEST_FIX, FOLLOW_UPS, TEST_FIX, brief_project, brief_steps, engine_module,
    task_field,
)
from test_brief import python_rests
from test_slow_suite import SLOW, SLOW_SECONDS, ctest_junit

# Step S6 contract 7: the sentences, word for word; {item} is the bug ID.
MODEL_FIX_TE2 = ("Then fix the bug in a copy of the project outside the repository, as the design "
                 "and the Test Manager's triage say, changing only files that a fix PR may "
                 "change, and save the fix as reports/model-fix.patch, a patch from the "
                 "project's root that `git apply` takes; <copy> in your checks is that copy. "
                 "With the fix, every test of {item} passes, and every other test that must pass "
                 "still passes (R27). The model fix never merges: the Developer writes the fix "
                 "in PR B.")
MODEL_FIX_REVIEW = ("The PR's model fix is reports/model-fix.patch, the `## Model fix` of its "
                    "description: apply it with `git apply` in a copy of the project outside the "
                    "repository, <copy> in your checks, run the tests with it, and judge it "
                    "against the design and the Test Manager's triage. Where the design leaves a "
                    "choice open, try a second fix with the other choice; a test that fails a "
                    "correct fix is a finding (R27).")
TM5_SENTENCE = (
    "triage the bug report in Input: a bug, for which the Test Engineer writes a reproduction "
    "test and a model fix; a bug whose fix changes approved documents, such as the "
    "architecture, an ADR, an interface design, or a test plan, for which the Architect plans "
    "every document and test change first in one documents PR (R30): name each document that "
    "changes; or a misunderstood requirement, which goes to the Product Manager as a change. "
    "Name the features it touches. For a bug, say what a correct fix must do, as the design "
    "says, and each choice that the design leaves open, so that the model fix and its reviews "
    "follow your triage (R27). Change no file.")
# Today's own sentences of TE2 and of TM2 on a bug (brief.py), which stay.
TE2_TODAY = ("write a test named with {item} that reproduces the bug in Input and fails on the "
             "current code for the reported reason.")
TM2_BUG = ("review the reproduction tests of {item} against the bug report in Input: each test's "
           "name starts with {item}, and each fails on the current code for the reported reason "
           "(R09, R15).")
# The platform-skip sentence that ends a code task's own sentences (F07 D69).
D69 = ("A test that the test plan runs only on another platform is skipped here, and "
       "troy-check code reports it under R09 or R10; CI checks it, so name it in your report "
       "and do not count it as a failure.")
# R27's words, which no other task's Task holds (contract 7), lowercase.
R27_WORDS = ("model fix", "model-fix.patch", "(r27)")

# Step S6 contract 8: the model run, by language, with and without R26's selection.
PY_MODEL = "PYTHONPATH=<copy>/src {run} pytest --junitxml=reports/model-junit.xml || true"
PY_MODEL_SELECTED = ("PYTHONPATH=<copy>/src {run} pytest -k {selection} "
                     "--junitxml=reports/model-junit.xml || true")
CPP_MODEL = ("(cd <copy> && {run} cmake --preset coverage && {run} cmake --build --preset "
             "coverage && {run} ctest --preset coverage --output-junit "
             "\"$OLDPWD/reports/model-junit.xml\") || true")
CPP_MODEL_SELECTED = ("(cd <copy> && {run} cmake --preset coverage && {run} cmake --build "
                      "--preset coverage && {run} ctest --preset coverage -R {selection} "
                      "--output-junit \"$OLDPWD/reports/model-junit.xml\") || true")
MODEL_OPTIONS = " --model-fix reports/model-fix.patch --model-junit reports/model-junit.xml"
TROY_CHECK_START = " python .troy-mode/checks/troy_check.py code "
B12_FIX = "[B12 B/B fix] Crash on empty history"
B13_DOCS = "[docs] Explain the tab count"
B13_PLAN = "[docs] Change the documents for B13"
# The test file that the slow clones' PR A branch adds, by language.
PY_B13_TEST = ('"""Tests of B13."""\n\n\ndef test_b13_counts_tabs():\n'
               '    """Fails before the fix."""\n    assert True\n')
CPP_B13_TEST = "#include <gtest/gtest.h>\n\nTEST(TabCount, B13_CountsTabs) { EXPECT_EQ(1, 1); }\n"
PR_A_TASKS = ("TE2", "TM2", "CR1")

# Every brief of contract 7's "not in" list and the other tasks: label -> (task, item, title).
OTHERS = {
    "CR1 in PR B": ("CR1", "B12", None),
    "CR1 in PR B with its title": ("CR1", "B12", B12_FIX),
    "DV3 in PR B": ("DV3", "B12", None),
    "DV3 in PR B with its title": ("DV3", "B12", B12_FIX),
    "TM4 in PR B": ("TM4", "B12", None),
    "TE3 in a bug's test fix": ("TE3", "B12", BUG_TEST_FIX),
    "TM2 in a bug's test fix": ("TM2", "B12", BUG_TEST_FIX),
    "CR1 in a bug's test fix": ("CR1", "B12", BUG_TEST_FIX),
    "AR3 in PR A": ("AR3", "B13", BUG_A),
    "AR5 in PR A": ("AR5", "B13", BUG_A),
    "AR8 in PR A": ("AR8", "B13", BUG_A),
    "AR3 in a bug's [docs] PR": ("AR3", "B13", B13_DOCS),
    "AR4 in a bug's plan PR": ("AR4", "B13", B13_PLAN),
    "IF2 in a bug's plan PR": ("IF2", "B13", B13_PLAN),
    "TM1 in a bug's plan PR": ("TM1", "B13", B13_PLAN),
    "AR2 in a bug's plan PR": ("AR2", "B13", B13_PLAN),
    "IF3 in a bug's plan PR": ("IF3", "B13", B13_PLAN),
    "TM2 at stage 4": ("TM2", "F05", None),
    "CR1 at stage 3": ("CR1", "F04", None),
    "CR1 at stage 5": ("CR1", "F01", None),
    "TM2 in a feature's test fix": ("TM2", "F01", TEST_FIX),
    "CR1 in a feature's test fix": ("CR1", "F01", TEST_FIX),
    "TE3 in a feature's test fix": ("TE3", "F01", TEST_FIX),
    "TE4 in a feature's test fix": ("TE4", "F01", TEST_FIX),
    "TE1": ("TE1", "F05", None),
    "DV1": ("DV1", "F04", None),
    "DV2": ("DV2", "F01", None),
    "DV4": ("DV4", "F01", None),
    "TM3": ("TM3", "F01", None),
    "TM4 on a feature": ("TM4", "F01", None),
    "TM2 in version tests": ("TM2", "v0.1", None),
    "CR1 in version tests": ("CR1", "v0.1", None),
    "TE5": ("TE5", "v0.1", None),
    "TM7": ("TM7", "v0.1", None),
    "TM8": ("TM8", "v0.1", None),
    "AR1": ("AR1", None, None),
    "IF1": ("IF1", "F02", None),
    "AR2 at stage 1": ("AR2", "F02", None),
    "TM1 at stage 2": ("TM1", "F03", None),
    "IF3 at stage 2": ("IF3", "F03", None),
    "AR4 on a feature": ("AR4", "F01", None),
    "AR5 on a feature": ("AR5", "F01", None),
    "AR8 on a feature": ("AR8", "F01", None),
    "IF4": ("IF4", "F01", None),
    "TM6": ("TM6", "F01", None),
}
PR_B = ("CR1 in PR B", "CR1 in PR B with its title", "DV3 in PR B", "DV3 in PR B with its title")
_STATE: dict = {}


# ------------------------------------------------------------------ fixtures

def fakes() -> Fakes:
    """One set of fakes for every brief of this file, so every check names one mamba."""
    if "fakes" not in _STATE:
        _STATE["fakes"] = Fakes()
    return _STATE["fakes"]


def cpp_steps() -> list:
    """A C/C++ project with F01 at stage 5, B12 at step B, and B13 at step A."""
    return [base_step(base_files(lang="cpp")), *stages(F01, 4),
            bug_step("B12", "test", "Crash on empty history")]


def clone(name: str) -> Project:
    """A clone shared by this file's tests, built on first use. Tests must not change it.

    Args:
        name: ``py`` (``brief_project()``), ``cpp``, ``py slow``, or ``cpp slow``: the
            slow clones' last full run took 161.9 seconds, and their branch adds a test file
            of B13 in a commit titled as PR A.

    Returns:
        The clone.
    """
    if name == "py":
        return brief_project()
    if name not in _STATE:
        if name == "cpp":
            made = Project(cpp_steps())
        elif name == "py slow":
            made = Project(brief_steps())
            made.commit(BUG_A, {"tests/test_b13.py": PY_B13_TEST})
            write_file(made.root, "reports/junit.xml", SLOW)
        elif name == "cpp slow":
            made = Project(cpp_steps())
            made.commit(BUG_A, {"tests/b13_test.cc": CPP_B13_TEST})
            write_file(made.root, "reports/junit.xml", ctest_junit(SLOW_SECONDS))
        else:
            raise KeyError(name)
        _STATE[name] = made
    return _STATE[name]


def run_briefs(cases: dict) -> dict:
    """Runs briefs side by side.

    Args:
        cases: A label mapped to ``(clone name, task, item or None, title or None)``.

    Returns:
        Each label mapped to its outcome.
    """
    fakes()
    for name in sorted({case[0] for case in cases.values()}):
        clone(name)

    def run(case):
        """One brief."""
        name, task, item, title = case
        args = ["brief", "--task", task] + (["--item", item] if item else [])
        args += ["--title", title] if title else []
        return clone(name).run(*args, fakes=fakes())
    labels = list(cases)
    return dict(zip(labels, parallel(run, [cases[label] for label in labels])))


def card_suffix(task: str) -> str:
    """The text that a task's card sentences add at the end of its Task field."""
    cards = engine_module("cards")
    return "".join(" " + cards.sentence(row) for row in cards.rows_for(task))


def troy_check_line(checks: list) -> Optional[str]:
    """The one check that runs ``troy_check.py code``, or None without exactly one."""
    found = [check for check in checks if "troy_check.py" in check]
    return found[0] if len(found) == 1 else None


def run_of(checks: list) -> str:
    """The ``<mamba> run -n <environment>`` prefix, as the brief's ``troy-check`` line has it.

    Raises:
        AssertionError: The checks have no single ``troy-check`` line.
    """
    line = troy_check_line(checks)
    if line is None or TROY_CHECK_START not in line:
        raise AssertionError(f"no single troy-check line in {checks!r}")
    return line[:line.index(TROY_CHECK_START)]


def selection_of(checks: list, before: str, after: str) -> Optional[str]:
    """The quoted selection of the role's run of the PR's tests, as the check writes it.

    Args:
        checks: The brief's checks.
        before: The text right before the selection, `` -k `` or `` -R ``.
        after: The text right after it.

    Returns:
        The selection's text, or None when no check runs into ``reports/junit-pr.xml``.
    """
    line = next((check for check in checks
                 if "junit-pr.xml" in check and before in check and after in check), None)
    if line is None:
        return None
    start = line.index(before) + len(before)
    return line[start:line.index(after, start)]


def model_lines(checks: list) -> list:
    """The checks that run the tests with the model fix: those that name ``<copy>``."""
    return [check for check in checks if "<copy>" in check]


class ModelCase(FlowCase):
    """Reads briefs. It has no tests of its own."""

    outs: dict = {}

    def report(self, label: str) -> dict:
        """A brief's report, which must have exit 0."""
        return self.report_of(self.outs[label], 0, "brief")

    def task(self, label: str) -> str:
        """A brief's Task field."""
        return task_field(self.report(label)["prompt"])

    def assert_model_checks(self, label: str, model: str, worktree: bool,
                            cpp: bool = False) -> list:
        """Asserts the model run right before the troy-check line, which ends with the model
        options, and returns the checks.

        Args:
            label: The brief.
            model: The expected model run.
            worktree: Whether troy-check runs with ``--worktree``.
            cpp: Whether troy-check runs with ``--doc-warnings``.

        Returns:
            The checks.
        """
        checks = self.report(label)["checks"]
        self.assertGreaterEqual(len(checks), 2, checks)
        self.assertEqual(checks[-2], model, checks)
        self.assertEqual(model_lines(checks), [model], checks)
        line = checks[-1]
        self.assertEqual(troy_check_line(checks), line, checks)
        self.assertTrue(line.endswith(MODEL_OPTIONS), line)
        self.assertEqual(line.count("--model-fix"), 1, line)
        self.assertEqual(line.count("--model-junit"), 1, line)
        words = troy_check_step([line[:-len(MODEL_OPTIONS)]])
        self.assertEqual("--worktree" in words, worktree, words)
        self.assertEqual(option_value(words, "--doc-warnings"),
                         "reports/doxygen.log" if cpp else None, words)
        return checks


# ------------------------------------------------------------------ contract 7

class TaskSentenceTests(ModelCase):
    """TE2's, TM2's, CR1's, and TM5's Task fields in a bug's step A (contract 7)."""

    @classmethod
    def setUpClass(cls):
        """Runs TE2, TM2, and CR1 in B13's PR A, TM5 for B13, and CR1 in B12's PR B."""
        cls.outs = run_briefs({
            "TE2": ("py", "TE2", "B13", BUG_A),
            "TM2": ("py", "TM2", "B13", BUG_A),
            "CR1": ("py", "CR1", "B13", BUG_A),
            "TM5": ("py", "TM5", "B13", None),
            "CR1 in PR B": ("py", "CR1", "B12", None),
            "C/C++ TE2": ("cpp", "TE2", "B13", BUG_A),
        })

    def test_te2_task(self):
        """TE2's Task is today's sentence, a space, the model fix's sentence with B13, and then
        the platform skip."""
        self.assertEqual(self.task("TE2"),
                         f"TE2, {TE2_TODAY.format(item='B13')} {MODEL_FIX_TE2.format(item='B13')} "
                         f"{D69}{card_suffix('TE2')}")

    def test_te2_task_in_a_cpp_project(self):
        """The sentence does not depend on the language: TE2's Task holds it in a C/C++
        project too, right after today's sentence."""
        self.assertIn(f"TE2, {TE2_TODAY.format(item='B13')} {MODEL_FIX_TE2.format(item='B13')} ",
                      self.task("C/C++ TE2"))

    def test_tm2_task(self):
        """TM2's Task is its bug sentence, the review sentence, the platform skip, R25's
        sentence, and its card."""
        self.assertEqual(self.task("TM2"),
                         f"TM2, {TM2_BUG.format(item='B13')} {MODEL_FIX_REVIEW} {D69} "
                         f"{FOLLOW_UPS}{card_suffix('TM2')}")

    def test_cr1_task(self):
        """CR1's Task is its own sentence, the review sentence, and then what follows CR1's own
        sentence in PR B: the risk sentence, the platform skip, R25's sentence."""
        pr_b = self.task("CR1 in PR B")
        own_b = f"CR1, review the PR {B12_FIX}. "
        self.assertTrue(pr_b.startswith(own_b), pr_b)
        self.assertEqual(self.task("CR1"),
                         f"CR1, review the PR {BUG_A}. {MODEL_FIX_REVIEW} " + pr_b[len(own_b):])

    def test_each_sentence_once(self):
        """Each prompt holds its sentence once, in its Task field, and not the other's."""
        for label, sentence, other in (
                ("TE2", MODEL_FIX_TE2.format(item="B13"), MODEL_FIX_REVIEW),
                ("TM2", MODEL_FIX_REVIEW, MODEL_FIX_TE2.format(item="B13")),
                ("CR1", MODEL_FIX_REVIEW, MODEL_FIX_TE2.format(item="B13"))):
            with self.subTest(brief=label):
                prompt = self.report(label)["prompt"]
                self.assertEqual(prompt.count(sentence), 1, prompt)
                self.assertIn(sentence, task_field(prompt))
                self.assertNotIn(other, prompt)

    def test_tm5_task(self):
        """TM5's Task is the contract's sentence: a reproduction test and a model fix, and what
        a correct fix must do (R27)."""
        self.assertEqual(self.task("TM5"), f"TM5, {TM5_SENTENCE}{card_suffix('TM5')}")


class OtherBriefTests(ModelCase):
    """Every other task and context: no R27 words, no model run (contracts 7 and 8)."""

    @classmethod
    def setUpClass(cls):
        """Runs every brief of ``OTHERS`` on the Python clone."""
        cls.outs = run_briefs({label: ("py", *spec) for label, spec in OTHERS.items()})

    def test_pr_b_gets_no_model_fix(self):
        """Planted bug "the sentence in PR B's brief": CR1 and DV3 in PR B, with and without its
        title, hold neither sentence and run no model fix."""
        for label in PR_B:
            with self.subTest(brief=label):
                report = self.report(label)
                self.assertNotIn(MODEL_FIX_REVIEW, report["prompt"])
                self.assertNotIn("Then fix the bug in a copy", report["prompt"])
                self.assertEqual(model_lines(report["checks"]), [], report["checks"])
                self.assertNotIn("--model-fix", troy_check_line(report["checks"]) or "")

    def test_no_other_task_names_the_model_fix(self):
        """No other task's Task holds ``model fix``, ``model-fix.patch``, or ``(R27)``: PR B, a
        bug's test fix, PR A's AR3, AR5, and AR8, a bug's [docs] and plan PRs, a feature's
        and a version's TM2 and CR1, and every other task."""
        for label in OTHERS:
            with self.subTest(brief=label):
                field = self.task(label).lower()
                for words in R27_WORDS:
                    self.assertNotIn(words, field)

    def test_no_other_check_runs_the_model_fix(self):
        """No other brief's checks run the model fix, and no troy-check line names
        ``--model-fix`` or ``--model-junit``."""
        for label in OTHERS:
            with self.subTest(brief=label):
                report = self.report(label)
                self.assertEqual(model_lines(report["checks"]), [], report["checks"])
                for check in report["checks"]:
                    self.assertNotIn("model-junit", check)
                    self.assertNotIn("model-fix", check)


# ------------------------------------------------------------------ contract 8

class PythonChecksTests(ModelCase):
    """The checks of TE2, TM2, and CR1 in a Python bug's PR A (contract 8)."""

    @classmethod
    def setUpClass(cls):
        """Runs the three briefs in B13's PR A."""
        cls.outs = run_briefs({task: ("py", task, "B13", BUG_A) for task in PR_A_TASKS})

    def test_model_run_right_before_troy_check(self):
        """The model run is the contract's line, with the checks' own run prefix, once, right
        before troy-check, whose line ends with the model options (``--worktree`` for TE2)."""
        for task in PR_A_TASKS:
            with self.subTest(task=task):
                checks = self.report(task)["checks"]
                self.assert_model_checks(task, PY_MODEL.format(run=run_of(checks)),
                                         worktree=task == "TE2")

    def test_pack_steps_are_unchanged(self):
        """Before the model run: the Python pack's steps of today, in order."""
        for task in PR_A_TASKS:
            with self.subTest(task=task):
                checks = self.report(task)["checks"]
                self.assertEqual([pack_words(check)[2] for check in checks[:-2]],
                                 python_rests(False))

    def test_troy_check_keeps_both_reports(self):
        """Below R26's limit troy-check still reads ``reports/junit.xml`` and the coverage, and
        its title is PR A's."""
        for task in PR_A_TASKS:
            with self.subTest(task=task):
                line = troy_check_line(self.report(task)["checks"]) or ""
                words = troy_check_step([line.removesuffix(MODEL_OPTIONS)])
                self.assertEqual(option_value(words, "--junit"), "reports/junit.xml")
                self.assertEqual(option_value(words, "--coverage"), "reports/coverage.xml")
                self.assertEqual(option_value(words, "--title"), BUG_A)

    def test_prompt_lists_the_model_run(self):
        """The prompt's checks list the model run right before troy-check, as the report's."""
        for task in PR_A_TASKS:
            with self.subTest(task=task):
                report = self.report(task)
                lines = report["prompt"].split("\n")
                model = PY_MODEL.format(run=run_of(report["checks"]))
                self.assertIn(f"- {model}", lines)
                at = lines.index(f"- {model}")
                self.assertEqual(lines[at + 1], f"- {report['checks'][-1]}")


class CppChecksTests(ModelCase):
    """The checks of TE2, TM2, and CR1 in a C/C++ bug's PR A, and PR B's (contract 8)."""

    @classmethod
    def setUpClass(cls):
        """Runs the three briefs in B13's PR A, and CR1 and DV3 in B12's PR B."""
        cases = {task: ("cpp", task, "B13", BUG_A) for task in PR_A_TASKS}
        cases.update({"CR1 in PR B": ("cpp", "CR1", "B12", None),
                      "DV3 in PR B": ("cpp", "DV3", "B12", None)})
        cls.outs = run_briefs(cases)

    def test_model_run_right_before_troy_check(self):
        """The model run is the contract's one line, which builds and runs the tests in
        ``<copy>`` into ``$OLDPWD/reports/model-junit.xml``, right before troy-check, whose line
        ends with the model options after ``--doc-warnings`` (and ``--worktree`` for TE2)."""
        for task in PR_A_TASKS:
            with self.subTest(task=task):
                checks = self.report(task)["checks"]
                self.assert_model_checks(task, CPP_MODEL.format(run=run_of(checks)),
                                         worktree=task == "TE2", cpp=True)

    def test_pack_steps_come_first(self):
        """The C/C++ pack's steps, from ``cmake --preset coverage`` to Doxygen, come before the
        model run, as in PR B's brief."""
        pr_b = self.report("CR1 in PR B")["checks"]
        for task in PR_A_TASKS:
            with self.subTest(task=task):
                self.assertEqual(self.report(task)["checks"][:-2], pr_b[:-1])

    def test_pr_b_checks_are_unchanged(self):
        """Planted bug "the sentence in PR B's brief": CR1 and DV3 in PR B run no model fix,
        and troy-check names no model option."""
        for label in ("CR1 in PR B", "DV3 in PR B"):
            with self.subTest(brief=label):
                checks = self.report(label)["checks"]
                self.assertEqual(model_lines(checks), [], checks)
                self.assertNotIn("model", troy_check_line(checks) or "", checks)
                self.assertNotIn(MODEL_FIX_REVIEW, self.report(label)["prompt"])


class SlowSuiteTests(ModelCase):
    """Above R26's limit: the model run takes the PR's selection, ``main_checks`` the full
    model run (contract 8)."""

    @classmethod
    def setUpClass(cls):
        """Runs the three briefs in B13's PR A on both slow clones."""
        cases = {("py", task): ("py slow", task, "B13", BUG_A) for task in PR_A_TASKS}
        cases.update({("cpp", task): ("cpp slow", task, "B13", BUG_A) for task in PR_A_TASKS})
        cls.outs = run_briefs(cases)

    def selection(self, lang: str, checks: list) -> str:
        """The quoted selection of the role's run of the PR's tests, which must name B13 and
        the branch's test file, so it is quoted."""
        if lang == "py":
            found = selection_of(checks, " pytest -k ", " --junitxml=reports/junit-pr.xml")
            words = ("b13_", "test_b13.py")
        else:
            found = selection_of(checks, " -R ", " --output-junit")
            words = ("B13_", "TabCount")
        self.assertIsNotNone(found, f"no run of the PR's tests in {checks!r}")
        for word in words:
            self.assertIn(word, found)
        self.assertTrue(found.startswith("'"), found)
        return found

    def test_model_run_takes_the_selection(self):
        """Python ``pytest -k <selection>``, C/C++ ``ctest ... -R <selection>``, quoted as the
        role's own run of the PR's tests, right before troy-check."""
        for lang, task in self.outs:
            with self.subTest(lang=lang, task=task):
                checks = self.report((lang, task))["checks"]
                template = PY_MODEL_SELECTED if lang == "py" else CPP_MODEL_SELECTED
                model = template.format(run=run_of(checks),
                                        selection=self.selection(lang, checks))
                self.assert_model_checks((lang, task), model, worktree=task == "TE2",
                                         cpp=lang == "cpp")

    def test_troy_check_reads_the_pr_report(self):
        """troy-check reads ``reports/junit-pr.xml`` without coverage, and the model options
        end its line."""
        for lang, task in self.outs:
            with self.subTest(lang=lang, task=task):
                line = troy_check_line(self.report((lang, task))["checks"]) or ""
                self.assertTrue(line.endswith(MODEL_OPTIONS), line)
                words = troy_check_step([line.removesuffix(MODEL_OPTIONS)])
                self.assertEqual(option_value(words, "--junit"), "reports/junit-pr.xml")
                self.assertIsNone(option_value(words, "--coverage"))

    def test_main_checks_hold_the_full_model_run(self):
        """``main_checks`` run the full model run, without a selection, right before the full
        troy-check line, which ends with the model options."""
        for lang, task in self.outs:
            with self.subTest(lang=lang, task=task):
                report = self.report((lang, task))
                self.assertIn("main_checks", report, sorted(report))
                main = report["main_checks"]
                template = PY_MODEL if lang == "py" else CPP_MODEL
                self.assertEqual(main[-2], template.format(run=run_of(main)), main)
                self.assertEqual(model_lines(main), [main[-2]], main)
                self.assertTrue(main[-1].endswith(MODEL_OPTIONS), main[-1])
                words = troy_check_step([main[-1].removesuffix(MODEL_OPTIONS)])
                self.assertEqual(option_value(words, "--junit"), "reports/junit.xml")


if __name__ == "__main__":
    unittest.main()
