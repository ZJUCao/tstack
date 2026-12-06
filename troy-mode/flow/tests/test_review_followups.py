"""R25's sentence for the reviewers in the briefs (step S4 contract 2 and 6; tstack #146).

Written from the step S4 contract (sections 2 and 6), the plan after v0.2 (section 4.3's S4
bullet and section 5.2's row S4), and tstack issue #146 before the code exists. The engine adds
one fixed sentence, word for word the plan's, to the Task field of AR2, AR8, CR1, CR2, and TM2,
once, in every context where it briefs them: a feature's stage, a feature's test fix or
``[docs]`` side PR, a bug's PRs, a version's tests, a release's security review, and a rule's
cleanup PRs. It comes after the task's own text and every sentence the engine adds today (a
team's sentence, the mock notes, CR1's risk sentence, the platform skip, R26's slow-suite
sentence), and before the card sentences. Read first, Input, Round, the checks, and the
report's other keys do not change, and no other task gets it. The engine reads no follow-up for
a brief: ``brief.py`` does not import ``troyflow.followups``, so the exam's view of the brief's
modules holds no ``followups.py``, ``github.py``, ``issuedata.py``, or ``ci.py``.

Fixtures. Black-box: ``troy_flow.py brief ... --json`` runs as a subprocess on
``stops_helpers.brief_project()`` and ``rules_project()``, each review with an Input file that
holds a ``Follow-ups already recorded:`` block and ``--round 2``. AR5, which every one of these
contexts allows and which gets neither the sentence nor a card, is briefed beside each review
with the same item, title, Input, and Round, so the review's Read first and report keys are
compared with a brief of the same engine. The card sentences and paths that end a brief come
from this repository's ``troyflow.cards``, so these tests do not depend on a card's words. CR2
runs on a review branch made as ``test_security_brief`` makes it; the team briefs run in F05's
team worktree (``teams2_helpers.add_team``); the slow-suite briefs run on a clone whose
``reports/junit.xml`` took 161.9 seconds, as ``test_slow_suite`` writes it. A clone that cannot
be built (``rules_project`` checks the template's R rows) fails only the briefs on it.

Planted bugs of the step S4 contract (section 6) caught here:

- "R25's sentence in an author's brief": ``OtherTaskTests.test_no_author_brief_holds_it``.
- "The sentence missing from AR8 or CR2": ``ReviewSentenceTests.test_sentence_once_in_every_
  context`` (every AR8 context) and ``Cr2SentenceTests.test_task_line_ends_with_the_sentence``.
- "R25's sentence twice": ``ReviewSentenceTests.test_sentence_once_in_every_context`` and
  ``test_sentence_is_nowhere_else_in_the_report``, and ``Cr2SentenceTests``.
- "R25's sentence after the card sentence": ``ReviewSentenceTests.test_sentence_precedes_the_
  cards`` (AR2's and TM2's contexts) and ``TeamAndSlowTests``.
- "R25's sentence missing in a non-stage context (bug PR A TM2, version tests TM2, a [docs] side
  PR's AR2, a release's CR2)": ``ReviewSentenceTests.test_sentence_once_in_every_context``
  (those contexts) and ``Cr2SentenceTests.test_task_line_ends_with_the_sentence``.
- "R25's sentence in Read first or Input": ``ReviewSentenceTests.test_read_first_is_unchanged``,
  ``test_input_and_round_are_unchanged``, and ``test_sentence_is_nowhere_else_in_the_report``,
  and ``Cr2SentenceTests.test_read_first_input_and_round_are_unchanged``.
- "``brief.py`` importing ``followups``": ``InstructionSetTests``.

On ``origin/main`` (``f5ffcb8``) ``InstructionSetTests`` passes, and so do the subtests of
``test_read_first_is_unchanged``, ``test_input_and_round_are_unchanged``,
``test_sentence_is_nowhere_else_in_the_report``, ``test_report_keys_are_unchanged``, and
``OtherTaskTests`` on ``brief_project()``, because no brief holds the sentence yet; every test
of the sentence's presence and place fails. With step S4's ``rule_helpers`` (which asks the
rules template for R01 to R26), the briefs on ``rules_project()`` and ``Cr2SentenceTests``
(``test_security_brief`` builds a rule clone when imported) fail there too.

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_review_followups.py" -v
"""

import ast
import json
import sys
import unittest
from pathlib import Path
from typing import Optional

from flow_helpers import (
    ARCHITECTURE, PLUGIN_ROOT, REQUIREMENTS, RULES, Fakes, FlowCase, Outcome, Project, new_dir,
    parallel, run_engine, write_file,
)
from stops_helpers import (
    BUG_A, BUG_TEST_FIX, DOCS_UPDATE, REFACTOR, RULE_TEST_FIX, TEST_FIX, brief_project,
    brief_steps, engine_module, read_first_items, rules_project, task_field,
)
from teams2_helpers import add_team
from test_slow_suite import JUNIT, SLOW, SLOW_SECONDS, WHICH_ID, r26_sentence

# The platform-skip sentence that ends a code task's own sentences (F07 D69).
D69 = ("A test that the test plan runs only on another platform is skipped here, and "
       "troy-check code reports it under R09 or R10; CI checks it, so name it in your report "
       "and do not count it as a failure.")

# R25's sentence, word for word from the step S4 contract (section 2) and plan 4.3.
R25 = ("List the work that you leave to a later PR under `Outside this PR:` after your findings, "
       "one line each with the change, the file and line or the section, and the role that makes "
       "it; never as a finding. For each follow-up that Input names as done by this PR, check "
       "that it is done; one that is not is a blocking finding.")
OUTSIDE = "Outside this PR:"
# A later round's Input, as the main session writes it (step S4 contract 3).
INPUT = ("Round 1's findings and the author's answers are in the PR's comments.\n\n"
         "Follow-ups already recorded:\n"
         "- #41.1: Check that --help writes nothing to the error stream, tests/test_cli.py, "
         "Test Engineer.\n")
ROUND = "2"
# AR2's own text (brief.py today), for an item and its folder.
AR2_TEXT = ("AR2, review the interface design of {item} in {folder}/design.md and fill its "
            "section 4 in both languages. Change nothing else in the design or its mirror, not "
            "even the header or the change log.")
AR8_START = "AR8, rule on each open finding of round 3 of the review of "
AR8_END = "Change no file."
# Every context of a review task: a label mapped to (clone, task, item, title).
REVIEWS = {
    "AR2 at stage 1": ("briefs", "AR2", "F02", None),
    "AR2 in a [docs] side PR": ("briefs", "AR2", "F01", DOCS_UPDATE),
    "AR8 at stage 2": ("briefs", "AR8", "F03", None),
    "AR8 at stage 3": ("briefs", "AR8", "F04", None),
    "AR8 at stage 4": ("briefs", "AR8", "F05", None),
    "AR8 at stage 5": ("briefs", "AR8", "F01", None),
    "AR8 in a feature's test fix": ("briefs", "AR8", "F01", TEST_FIX),
    "AR8 in bug PR A": ("briefs", "AR8", "B13", BUG_A),
    "AR8 in bug PR B": ("briefs", "AR8", "B12", None),
    "AR8 in a bug's test fix": ("briefs", "AR8", "B12", BUG_TEST_FIX),
    "AR8 in version tests": ("briefs", "AR8", "v0.1", None),
    "AR8 in a rule's refactor": ("rules", "AR8", "P01", REFACTOR),
    "AR8 in a rule's test fix": ("rules", "AR8", "P01", RULE_TEST_FIX),
    "CR1 at stage 3": ("briefs", "CR1", "F04", None),
    "CR1 at stage 4": ("briefs", "CR1", "F05", None),
    "CR1 at stage 5": ("briefs", "CR1", "F01", None),
    "CR1 in a feature's test fix": ("briefs", "CR1", "F01", TEST_FIX),
    "CR1 in bug PR A": ("briefs", "CR1", "B13", BUG_A),
    "CR1 in bug PR B": ("briefs", "CR1", "B12", None),
    "CR1 in a bug's test fix": ("briefs", "CR1", "B12", BUG_TEST_FIX),
    "CR1 in version tests": ("briefs", "CR1", "v0.1", None),
    "CR1 in a rule's refactor": ("rules", "CR1", "P01", REFACTOR),
    "CR1 in a rule's test fix": ("rules", "CR1", "P01", RULE_TEST_FIX),
    "TM2 at stage 4": ("briefs", "TM2", "F05", None),
    "TM2 in a feature's test fix": ("briefs", "TM2", "F01", TEST_FIX),
    "TM2 in bug PR A": ("briefs", "TM2", "B13", BUG_A),
    "TM2 in a bug's test fix": ("briefs", "TM2", "B12", BUG_TEST_FIX),
    "TM2 in version tests": ("briefs", "TM2", "v0.1", None),
    "TM2 in a rule's test fix": ("rules", "TM2", "P01", RULE_TEST_FIX),
}
# The folder of each feature whose AR2 brief is checked word for word.
FOLDERS = {"F01": "docs/features/F01-count-words", "F02": "docs/features/F02-count-lines"}
# Every author task (contract 2), in its contexts, some with --premise: (clone, task, item,
# title, premise).
AUTHORS = {
    "IF1": ("briefs", "IF1", "F02", None, False),
    "IF2": ("briefs", "IF2", "F02", None, False),
    "IF2 in a [docs] side PR": ("briefs", "IF2", "F01", DOCS_UPDATE, False),
    "TM1": ("briefs", "TM1", "F03", None, False),
    "TM1 in a [docs] side PR": ("briefs", "TM1", "F01", DOCS_UPDATE, False),
    "TM7": ("briefs", "TM7", "v0.1", None, False),
    "DV1": ("briefs", "DV1", "F04", None, False),
    "DV2": ("briefs", "DV2", "F01", None, False),
    "DV2 with --premise": ("briefs", "DV2", "F01", None, True),
    "DV3": ("briefs", "DV3", "B12", None, False),
    "DV4": ("briefs", "DV4", "F01", None, False),
    "DV5": ("rules", "DV5", "P01", REFACTOR, False),
    "TE1": ("briefs", "TE1", "F05", None, False),
    "TE1 with --premise": ("briefs", "TE1", "F05", None, True),
    "TE2": ("briefs", "TE2", "B13", BUG_A, False),
    "TE3 in a feature's test fix": ("briefs", "TE3", "F01", TEST_FIX, False),
    "TE3 in a bug's test fix": ("briefs", "TE3", "B12", BUG_TEST_FIX, False),
    "TE3 in version tests": ("briefs", "TE3", "v0.1", None, False),
    "TE4": ("briefs", "TE4", "F01", TEST_FIX, False),
    "TE5": ("briefs", "TE5", "v0.1", None, False),
    "TE6": ("rules", "TE6", "P01", RULE_TEST_FIX, False),
    "AR1": ("briefs", "AR1", None, None, False),
}
# The other tasks that contract 2 names as getting no sentence.
OTHERS = {
    "AR3": ("briefs", "AR3", "F01", None, False),
    "AR4": ("briefs", "AR4", "F01", None, False),
    "AR5": ("briefs", "AR5", "F01", None, False),
    "AR5 in a feature's test fix": ("briefs", "AR5", "F01", TEST_FIX, False),
    "AR6": ("rules", "AR6", "P01", None, False),
    "AR7 for a version": ("briefs", "AR7", "v0.1", None, False),
    "AR7 for a feature": ("briefs", "AR7", "F01", None, False),
    "IF3": ("briefs", "IF3", "F03", None, False),
    "IF4": ("briefs", "IF4", "F01", None, False),
    "TM3": ("briefs", "TM3", "F01", None, False),
    "TM4": ("briefs", "TM4", "F01", None, False),
    "TM5": ("briefs", "TM5", "B13", None, False),
    "TM6": ("briefs", "TM6", "F01", None, False),
    "TM8": ("briefs", "TM8", "v0.1", None, False),
}
# The team briefs in F05's team worktree and the slow-suite briefs: label -> (task, item).
TEAM = {"AR8 in F05's team": ("AR8", "F05"), "CR1 in F05's team": ("CR1", "F05"),
        "TM2 in F05's team": ("TM2", "F05")}
SLOW_BRIEFS = {"CR1 on a slow suite": ("CR1", "F01"), "TM2 on a slow suite": ("TM2", "F05")}
FLOW_MODULES = ("followups.py", "github.py", "issuedata.py", "ci.py")
_STATE: dict = {}
PROJECTS = {"briefs": brief_project, "rules": rules_project}


# ------------------------------------------------------------------ fixtures

def shared_fakes() -> Fakes:
    """One set of fakes for every brief of this file."""
    if "fakes" not in _STATE:
        _STATE["fakes"] = Fakes()
    return _STATE["fakes"]


def clones() -> dict:
    """Builds both clones once; maps each clone's name to None, or to why it cannot be built."""
    if "clones" not in _STATE:
        ready = {}
        for name, make in PROJECTS.items():
            try:
                make()
                ready[name] = None
            except AssertionError as exc:
                ready[name] = f"the {name} clone cannot be built: {exc}"
        _STATE["clones"] = ready
    return _STATE["clones"]


def input_file() -> Path:
    """The Input file of every review brief, written once with LF line ends."""
    if "input" not in _STATE:
        folder = new_dir("r25input")
        write_file(folder, "input.md", INPUT)
        _STATE["input"] = folder / "input.md"
    return _STATE["input"]


def brief(clone: str, task: str, item: Optional[str], title: Optional[str],
          premise: bool = False, later_round: bool = False) -> Outcome:
    """Runs one brief on a shared clone, or gives a failed outcome that says why the clone is
    missing.

    Args:
        clone: ``briefs`` or ``rules``.
        task: The task ID.
        item: The ``--item`` value, or None.
        title: The ``--title`` value, or None.
        premise: Whether to pass ``--premise``.
        later_round: Whether to pass the Input file and ``--round 2``.

    Returns:
        The outcome.
    """
    why = clones()[clone]
    if why is not None:
        return Outcome(2, "", why, None)
    args = ["brief", "--task", task] + (["--item", item] if item else [])
    args += (["--title", title] if title else []) + (["--premise"] if premise else [])
    if later_round:
        args += ["--input-file", str(input_file()), "--round", ROUND]
    return PROJECTS[clone]().run(*args, fakes=shared_fakes())


def card_rows(task: str) -> list:
    """This repository's card rows of a task, from ``troyflow.cards``."""
    return engine_module("cards").rows_for(task)


def card_suffix(task: str) -> str:
    """The text that a task's card sentences add at the end of its Task field."""
    cards = engine_module("cards")
    return "".join(" " + cards.sentence(row) for row in card_rows(task))


def card_paths(task: str) -> list:
    """The absolute paths that a task's cards add at the end of its Read first."""
    cards = engine_module("cards")
    return [cards.absolute(row) for row in card_rows(task)]


def input_lines(prompt: str) -> Optional[list]:
    """The prompt's lines between ``Input:`` and ``Round:``, or None without such lines."""
    lines = prompt.split("\n")
    if "Input:" not in lines:
        return None
    start = lines.index("Input:") + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("Round: ")), None)
    return None if end is None else lines[start:end]


class SentenceCase(FlowCase):
    """Reads the part of a Task field before R25's sentence. It has no tests of its own."""

    def before(self, report: dict, task: str) -> str:
        """The Task field before `` <R25><card sentences>``, after checking that it ends so.

        Args:
            report: A review's report.
            task: Its task ID, whose card sentences must follow R25's sentence.

        Returns:
            The Task field's text before the sentence.
        """
        field = task_field(report["prompt"])
        end = f" {R25}{card_suffix(task)}"
        self.assertTrue(field.endswith(end),
                        f"the Task field does not end with R25's sentence and then the cards: "
                        f"{field[-700:]!r}")
        return field[:-len(end)]


# ------------------------------------------------------------------ reviews

class ReviewSentenceTests(SentenceCase):
    """AR2, AR8, CR1, and TM2 in every context: the sentence once, in its place, and nothing
    else of the brief changed (contract 2)."""

    @classmethod
    def setUpClass(cls):
        """Runs every review, and AR5 with the same item and title, side by side, all with the
        Input file and round 2."""
        clones()
        partners = {(spec[0], spec[2], spec[3]) for spec in REVIEWS.values()}
        jobs = [("review", label) for label in REVIEWS] + [("AR5", key) for key in partners]

        def run(job):
            """One review or one AR5 brief."""
            kind, key = job
            if kind == "review":
                clone, task, item, title = REVIEWS[key]
                return brief(clone, task, item, title, later_round=True)
            clone, item, title = key
            return brief(clone, "AR5", item, title, later_round=True)
        outs = dict(zip(jobs, parallel(run, jobs)))
        cls.reviews = {label: outs[("review", label)] for label in REVIEWS}
        cls.partners = {key: outs[("AR5", key)] for key in partners}

    def review(self, label: str) -> dict:
        """A review's report, checked."""
        return self.report_of(self.reviews[label], 0, "brief")

    def partner(self, label: str) -> dict:
        """AR5's report in the review's context, checked."""
        clone, _, item, title = REVIEWS[label]
        return self.report_of(self.partners[(clone, item, title)], 0, "brief")

    def test_sentence_once_in_every_context(self):
        """Planted bugs "missing from AR8", "missing in a non-stage context", and "twice": the
        prompt holds the sentence exactly once, in its Task field."""
        for label in REVIEWS:
            with self.subTest(review=label):
                prompt = self.review(label)["prompt"]
                self.assertEqual(prompt.count(R25), 1, prompt)
                self.assertIn(R25, task_field(prompt))
                self.assertEqual(prompt.count(OUTSIDE), 1, prompt)

    def test_sentence_precedes_the_cards(self):
        """Planted bug "after the card sentence": the Task field ends with the sentence and then
        the task's card sentences (AR2's and TM2's), so nothing else follows it."""
        for label, (_, task, _, _) in REVIEWS.items():
            with self.subTest(review=label):
                self.before(self.review(label), task)

    def test_sentence_follows_the_engines_sentences(self):
        """Before the sentence: AR2's own text, word for word; AR8's own text, which ends
        "Change no file."; and for CR1 and TM2, the platform-skip sentence, once (after CR1's
        mock notes and risk sentence)."""
        for label, (_, task, item, _) in REVIEWS.items():
            with self.subTest(review=label):
                before = self.before(self.review(label), task)
                if task == "AR2":
                    self.assertEqual(before, AR2_TEXT.format(item=item, folder=FOLDERS[item]))
                elif task == "AR8":
                    self.assertTrue(before.startswith(AR8_START), before[:200])
                    self.assertTrue(before.endswith(AR8_END), before[-200:])
                else:
                    self.assertTrue(before.startswith(f"{task}, "), before[:200])
                    self.assertTrue(before.endswith(" " + D69), before[-400:])
                    self.assertEqual(before.count(D69), 1, before)

    def test_read_first_is_unchanged(self):
        """Planted bug "in Read first": Read first is AR5's in the same context, then the task's
        cards, in the report and in the prompt; no entry holds the sentence."""
        for label, (_, task, _, _) in REVIEWS.items():
            with self.subTest(review=label):
                report, partner = self.review(label), self.partner(label)
                self.assertEqual(report["read_first"], partner["read_first"] + card_paths(task))
                self.assertEqual(read_first_items(report["prompt"]),
                                 read_first_items(partner["prompt"]) + card_paths(task))
                self.assertNotIn(OUTSIDE, "\n".join(read_first_items(report["prompt"])))

    def test_input_and_round_are_unchanged(self):
        """Planted bug "in Input": the report's Input is the file's text, and the prompt's Input
        lines are that text; Round is 2."""
        for label in REVIEWS:
            with self.subTest(review=label):
                report = self.review(label)
                self.assertEqual(report["input"], INPUT)
                self.assertEqual(input_lines(report["prompt"]), INPUT.rstrip("\n").split("\n"))
                self.assertEqual(report["round"], 2)
                self.assertIn(f"Round: {ROUND}", report["prompt"].split("\n"))

    def test_sentence_is_nowhere_else_in_the_report(self):
        """No key of the report but the prompt holds the sentence or its ``Outside this PR:``
        label: not Read first, Input, the checks, the notes, or any other."""
        for label in REVIEWS:
            with self.subTest(review=label):
                report = self.review(label)
                for key, value in report.items():
                    if key != "prompt":
                        text = json.dumps(value, ensure_ascii=False)
                        self.assertNotIn(OUTSIDE, text, key)
                        self.assertNotIn("never as a finding", text, key)

    def test_report_keys_are_unchanged(self):
        """The review's report has exactly the keys of AR5's in the same context."""
        for label in REVIEWS:
            with self.subTest(review=label):
                self.assertEqual(sorted(self.review(label)), sorted(self.partner(label)))


# ------------------------------------------------------------------ CR2

def security_module():
    """``test_security_brief``, imported on first use: importing it builds a rule clone's
    history, which needs the rules template's R rows."""
    import test_security_brief  # noqa: PLC0415
    return test_security_brief


def cr2_cases(security) -> dict:
    """The CR2 cases, a label mapped to the case and the Task line's tag and base words."""
    tag = security.TAG
    return {
        "first release, round 2": (security.Cr2Case(
            "first release, round 2", "first",
            lambda p: security.make_review(p, tag, [security.root_commit(p)]), "v0.1",
            ("--input-file", "", "--round", "2")), tag, "the first commit"),
        "a patch": (security.Cr2Case(
            "a patch", "patched",
            lambda p: security.make_review(
                p, "v0.1.1", [security.release_commit(p, "[docs] Release v0.1.0")]),
            "v0.1"), "v0.1.1", tag),
    }


class Cr2SentenceTests(FlowCase):
    """CR2, a release's security review, on its review branch, made as
    ``test_security_brief`` makes it (contract 2)."""

    @classmethod
    def setUpClass(cls):
        """Runs both CR2 cases side by side."""
        cls.outs, cls.cases = {}, {}
        try:
            cls.security, cls.missing = security_module(), None
        except AssertionError as exc:
            cls.security, cls.missing = None, f"test_security_brief cannot be imported: {exc}"
            return
        cls.cases = cr2_cases(cls.security)
        cls.outs = cls.security.run_cr2_cases([case for case, _, _ in cls.cases.values()])

    def report(self, label: str) -> dict:
        """A case's report, checked."""
        if self.missing is not None:
            self.fail(self.missing)
        return self.report_of(self.outs[label], 0, "brief")

    def test_task_line_ends_with_the_sentence(self):
        """Planted bugs "missing from CR2" and "missing in a release's CR2": the Task line is
        CR2's own, then one space and the sentence, which the prompt holds once."""
        for label in ("first release, round 2", "a patch"):
            with self.subTest(case=label):
                prompt = self.report(label)["prompt"]
                _, tag, since = self.cases[label]
                line = next(line for line in prompt.split("\n") if line.startswith("Task: "))
                self.assertEqual(line, f"{self.security.cr2_task(tag, since)} {R25}")
                self.assertEqual(prompt.count(R25), 1, prompt)

    def test_read_first_input_and_round_are_unchanged(self):
        """Read first holds the rules, the requirements, and the architecture; Input is the
        file's text and Round 2; no other key holds the sentence."""
        report = self.report("first release, round 2")
        text = self.security.INPUT_TEXT
        self.assertEqual(report["read_first"], [RULES, REQUIREMENTS, ARCHITECTURE])
        self.assertEqual(report["input"], text)
        self.assertEqual(input_lines(report["prompt"]), text.rstrip("\n").split("\n"))
        self.assertEqual(report["round"], 2)
        self.assertEqual(report["checks"], [])
        for key, value in report.items():
            if key != "prompt":
                self.assertNotIn(OUTSIDE, json.dumps(value, ensure_ascii=False), key)


# ------------------------------------------------------------------ teams and slow suites

class TeamAndSlowTests(SentenceCase):
    """The sentence after a team's sentence and after R26's slow-suite sentence (contract 2)."""

    @classmethod
    def setUpClass(cls):
        """Runs the team briefs in F05's worktree and the briefs on a slow suite."""
        team_project = Project(brief_steps())
        tree = add_team(team_project, "F05")
        slow_project = Project(brief_steps())
        write_file(slow_project.root, JUNIT, SLOW)
        jobs = [(tree, team_project.tmp, *spec) for spec in TEAM.values()]
        jobs += [(slow_project.root, slow_project.tmp, *spec) for spec in SLOW_BRIEFS.values()]
        outs = parallel(lambda job: checkout_brief(*job), jobs)
        cls.outs = dict(zip([*TEAM, *SLOW_BRIEFS], outs))
        cls.team_sentence = engine_module("teambrief").SENTENCE

    def report(self, label: str) -> dict:
        """A brief's report, checked."""
        return self.report_of(self.outs[label], 0, "brief")

    def test_after_the_team_sentence(self):
        """In F05's team worktree: AR8's sentence follows the team's sentence; TM2's follows
        the team's sentence and the platform skip; CR1's follows the platform skip, with the
        team's sentence before it; the prompt holds the sentence once."""
        for label, (task, _) in TEAM.items():
            with self.subTest(brief=label):
                report = self.report(label)
                self.assertIn("team", report)
                team = self.team_sentence.format(id=report["team"]["id"],
                                                 root=report["team"]["worktree"])
                before = self.before(report, task)
                self.assertEqual(report["prompt"].count(R25), 1)
                if task == "AR8":
                    self.assertTrue(before.endswith(" " + team), before[-500:])
                elif task == "TM2":
                    self.assertTrue(before.endswith(f" {team} {D69}"), before[-700:])
                else:
                    self.assertTrue(before.endswith(" " + D69), before[-500:])
                    self.assertIn(f" {team} ", before)

    def test_after_the_slow_suite_sentence(self):
        """With the last full run at 161.9 seconds: the sentence follows R26's sentence, which
        follows the platform skip; the prompt holds the sentence once."""
        for label, (task, item) in SLOW_BRIEFS.items():
            with self.subTest(brief=label):
                report = self.report(label)
                slow = r26_sentence(SLOW_SECONDS, WHICH_ID.format(id=item))
                before = self.before(report, task)
                self.assertTrue(before.endswith(f" {D69} {slow}"), before[-900:])
                self.assertEqual(report["prompt"].count(R25), 1)


def checkout_brief(repo: Path, cwd: Path, task: str, item: str) -> Outcome:
    """Runs ``brief --task <task> --item <item> --repo <repo> --json`` from a folder."""
    return run_engine(["brief", "--task", task, "--item", item, "--repo", str(repo), "--json"],
                      cwd, shared_fakes())


# ------------------------------------------------------------------ other tasks

class OtherTaskTests(FlowCase):
    """No author task and none of AR3 to AR7, IF3, IF4, TM3 to TM6, or TM8 gets the sentence
    (contract 2)."""

    @classmethod
    def setUpClass(cls):
        """Runs every brief side by side."""
        clones()
        specs = {**AUTHORS, **OTHERS}
        cls.outs = dict(zip(specs, parallel(lambda spec: brief(*spec), list(specs.values()))))

    def assert_without(self, names) -> None:
        """Asserts that none of the briefs holds the sentence or its label anywhere."""
        for name in names:
            with self.subTest(brief=name):
                report = self.report_of(self.outs[name], 0, "brief")
                text = json.dumps(report, ensure_ascii=False)
                self.assertNotIn(OUTSIDE, text)
                self.assertNotIn("never as a finding", text)
                self.assertNotIn(R25, report["prompt"])

    def test_no_author_brief_holds_it(self):
        """Planted bug "R25's sentence in an author's brief": IF1, IF2, TM1, TM7, DV1 to DV5,
        TE1 to TE6, and AR1, in their contexts and with ``--premise``."""
        self.assert_without(AUTHORS)

    def test_no_other_task_holds_it(self):
        """AR3, AR4, AR5, AR6, AR7, IF3, IF4, TM3, TM4, TM5, TM6, and TM8."""
        self.assert_without(OTHERS)


# ------------------------------------------------------------------ the instruction set

def exam_instructions():
    """The exam's ``troyexam.instructions``, imported from ``troy-mode/exam``."""
    folder = str(PLUGIN_ROOT / "troy-mode/exam")
    if folder not in sys.path:
        sys.path.insert(0, folder)
    from troyexam import instructions  # noqa: PLC0415
    return instructions


def imported_modules(source: str) -> set:
    """The ``troyflow`` modules that a module's source imports, relatively or by name."""
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level == 1 and module:
                found.add(module.split(".")[0])
            elif node.level == 1 or module == "troyflow":
                found.update(alias.name.split(".")[0] for alias in node.names)
            elif module.startswith("troyflow."):
                found.add(module.split(".")[1])
        elif isinstance(node, ast.Import):
            found.update(alias.name.split(".")[1] for alias in node.names
                         if alias.name.startswith("troyflow."))
    return found


class InstructionSetTests(unittest.TestCase):
    """The engine reads no follow-up for a brief, so the exam's view of the brief's modules
    stays as it is (contract 2)."""

    def test_brief_does_not_import_followups(self):
        """Planted bug "``brief.py`` importing ``followups``": brief.py imports no
        ``followups``, ``github``, ``issuedata``, or ``ci`` module."""
        source = (PLUGIN_ROOT / "troy-mode/flow/troyflow/brief.py").read_text(encoding="utf-8")
        found = imported_modules(source)
        self.assertIn("cards", found)
        for name in ("followups", "github", "issuedata", "ci"):
            with self.subTest(module=name):
                self.assertNotIn(name, found)

    def test_exam_view_holds_no_followups_module(self):
        """``brief_modules`` and ``instruction_files`` of this repository hold no
        ``troyflow/followups.py``, ``github.py``, ``issuedata.py``, or ``ci.py``."""
        instructions = exam_instructions()
        tree = instructions.FolderTree(PLUGIN_ROOT)
        modules = instructions.brief_modules(tree)
        files = instructions.instruction_files(tree)
        self.assertIn("troy-mode/flow/troyflow/brief.py", modules)
        for name in FLOW_MODULES:
            with self.subTest(module=name):
                self.assertNotIn(f"troy-mode/flow/troyflow/{name}", modules)
                self.assertNotIn(f"troy-mode/flow/troyflow/{name}", files)


if __name__ == "__main__":
    unittest.main()
