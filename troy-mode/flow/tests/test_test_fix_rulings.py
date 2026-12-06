"""The Test Manager's ruling in a feature's test-fix PR (R31, tstack #152; plan after v0.2, 4.5).

Written from the plan after v0.2 (section 4.5, "R31", and the S5 row of section 5.2), tstack
issue #152 (R31's rule and its "How"), and the step S5 contract (contract 7) before the code
exists. ``brief --task TM4 --item <F> --title "[<F> test-fix] ..."`` is allowed once the
feature's stage 4 has merged: at stage 5, at stage 6, and after acceptance. Its Task asks for a
ruling on a test that the Developer or a reviewer raised, and, once the implementation has
merged, adds that wrong code is a bug whose reproduction test the ruling describes. TM4 stays a
code task, so its checks and the platform-skip sentence follow. Without a title, TM4 is still
refused at stage 6 and allowed at stage 5 with today's sentence, and TM4 in a bug's PR B keeps
today's sentence.

Black-box: ``troy_flow.py brief ... --json`` runs as a subprocess on clones of
``flow_helpers``' seed project in which F01 is accepted and F02 stands at a chosen stage.

Planted bug of plan 5.2 (row S5) caught here:

- "TM4 allowed before stage 4": ``RulingTests.test_refused_before_the_tests_merged``.

Other slips these tests catch:

- TM4 still refused in a test-fix PR at stage 5 or 6 or after acceptance:
  ``RulingTests.test_allowed_once_the_tests_merged``;
- the "Wrong code" sentence before stage 5 merged, or missing after it, also for an accepted
  feature: ``RulingTests.test_task_at_stage_5`` and ``test_task_after_the_implementation``;
- today's TM4 sentence kept in the test-fix PR: the same two tests;
- the platform skip or the checks lost, or the checks named after another PR:
  ``RulingTests.test_checks_name_the_test_fix_pr`` and the Task tests;
- TM4 without a title allowed at stage 6, or its stage 5 or bug sentence changed:
  ``RulingTests.test_without_a_title_at_stage_6``, ``test_without_a_title_at_stage_5``, and
  ``test_bug_pr_b_keeps_todays_sentence``.

On ``origin/main`` (``eb89d33``) these pass by design, because today's behavior already matches
the sources: ``test_refused_before_the_tests_merged``, ``test_without_a_title_at_stage_6``,
``test_without_a_title_at_stage_5``, and ``test_bug_pr_b_keeps_todays_sentence``. Every other
test fails there: today TM4 does not belong to a test fix PR.

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_test_fix_rulings.py" -v
"""

import unittest

from flow_helpers import (
    F01, F02, FlowCase, Project, base_step, bug_step, option_value, parallel, stages,
    troy_check_step,
)
from stops_helpers import task_field

TEST_FIX = "[F02 test-fix] Wrong count in F02-T01"
CRASH = "Crash on empty history"
# The platform-skip sentence that ends a code task's own sentences (F07 D69).
D69 = ("A test that the test plan runs only on another platform is skipped here, and "
       "troy-check code reports it under R09 or R10; CI checks it, so name it in your report "
       "and do not count it as a failure.")
# Step S5 contract 7: TM4's sentence in a test-fix PR, and the one after the implementation.
RULING = ("rule on the disputed test in Input, which the Developer or a reviewer raised: is the "
          "test of F02 wrong, the code, or neither? Change no file.")
WRONG_CODE = "Wrong code is a bug: say what its reproduction test must show."
# Today's TM4 sentence, which a stage 5 brief and a bug's PR B keep.
TODAY = "rule on the disputed test in Input: is the test or the code of {item} wrong? Change no file."

# F01 accepted, F02 with its stages 1 to n merged: F02's current stage is n + 1.
HISTORIES = {
    "stage 4": [base_step(), *stages(F01, 6), *stages(F02, 3)],
    "stage 5": [base_step(), *stages(F01, 6), *stages(F02, 4)],
    "stage 6": [base_step(), *stages(F01, 6), *stages(F02, 5)],
    "accepted": [base_step(), *stages(F01, 6), *stages(F02, 6)],
    "bug B": [base_step(), *stages(F01, 2), bug_step("B12", "test", CRASH)],
}


class RulingTests(FlowCase):
    """TM4 in a feature's test-fix PR and around it (step S5 contract 7; issue #152 How)."""

    @classmethod
    def setUpClass(cls):
        """One clone per history, and every brief side by side."""
        names = list(HISTORIES)
        projects = dict(zip(names, parallel(lambda name: Project(HISTORIES[name]), names)))
        cls.cases = {
            "test fix at stage 4": ("stage 4", "F02", TEST_FIX),
            "test fix at stage 5": ("stage 5", "F02", TEST_FIX),
            "test fix at stage 6": ("stage 6", "F02", TEST_FIX),
            "test fix after acceptance": ("accepted", "F02", TEST_FIX),
            "no title at stage 5": ("stage 5", "F02", None),
            "no title at stage 6": ("stage 6", "F02", None),
            "bug PR B": ("bug B", "B12", None),
        }

        def run(case):
            """Runs TM4's brief on one clone."""
            clone, item, title = case
            args = ["brief", "--task", "TM4", "--item", item] + (["--title", title] if title
                                                                 else [])
            return projects[clone].run(*args)
        cls.outs = dict(zip(cls.cases, parallel(run, list(cls.cases.values()))))

    def task(self, name: str) -> str:
        """The Task field of a brief with exit 0."""
        return task_field(self.report_of(self.outs[name], 0, "brief")["prompt"])

    def test_allowed_once_the_tests_merged(self):
        """At stage 5, at stage 6, and after acceptance: exit 0, the test-manager, the test-fix
        title."""
        for name in ("test fix at stage 5", "test fix at stage 6", "test fix after acceptance"):
            with self.subTest(case=name):
                report = self.report_of(self.outs[name], 0, "brief")
                self.assertEqual((report["task"], report["role"], report["item"], report["title"]),
                                 ("TM4", "test-manager", "F02", TEST_FIX))

    def test_task_at_stage_5(self):
        """Stage 5 current, so the implementation has not merged: the ruling sentence, then the
        platform skip, and no "Wrong code" sentence."""
        self.assertEqual(self.task("test fix at stage 5"), f"TM4, {RULING} {D69}")

    def test_task_after_the_implementation(self):
        """Stage 5 merged, accepted features included: the ruling sentence, right away the
        "Wrong code" sentence, then the platform skip."""
        for name in ("test fix at stage 6", "test fix after acceptance"):
            with self.subTest(case=name):
                self.assertEqual(self.task(name), f"TM4, {RULING} {WRONG_CODE} {D69}")

    def test_checks_name_the_test_fix_pr(self):
        """TM4 is a code task: its checks end with troy-check code on the test-fix title, without
        ``--worktree``, as TM4 checks today."""
        for name in ("test fix at stage 5", "test fix at stage 6", "test fix after acceptance"):
            with self.subTest(case=name):
                report = self.report_of(self.outs[name], 0, "brief")
                words = troy_check_step(report["checks"])
                self.assertEqual(words[1:3], [".troy-mode/checks/troy_check.py", "code"])
                self.assertEqual(option_value(words, "--title"), TEST_FIX)
                self.assertNotIn("--worktree", words)

    def test_refused_before_the_tests_merged(self):
        """Planted bug "TM4 allowed before stage 4": stage 4 current, today's problem."""
        report = self.report_of(self.outs["test fix at stage 4"], 1, "brief")
        self.assertEqual(report["problems"],
                         ["F02's tests stage has not merged, so it has no tests to fix."])
        self.assertFalse(report.get("prompt"))

    def test_without_a_title_at_stage_6(self):
        """TM4 without a title at stage 6 stays refused, with today's problem."""
        report = self.report_of(self.outs["no title at stage 6"], 1, "brief")
        self.assertEqual(report["problems"],
                         ["TM4 does not belong to stage 6 of F02, its current stage."])

    def test_without_a_title_at_stage_5(self):
        """TM4 without a title at stage 5 stays allowed, with today's sentence."""
        self.assertEqual(self.task("no title at stage 5"),
                         f"TM4, {TODAY.format(item='F02')} {D69}")
        self.assertEqual(self.report_of(self.outs["no title at stage 5"])["title"], F02.title(5))

    def test_bug_pr_b_keeps_todays_sentence(self):
        """TM4 in a bug's PR B, with no title, keeps today's sentence."""
        self.assertEqual(self.task("bug PR B"), f"TM4, {TODAY.format(item='B12')} {D69}")


if __name__ == "__main__":
    unittest.main()
