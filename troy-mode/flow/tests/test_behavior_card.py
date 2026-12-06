"""The test-behavior card in the briefs (step S4 contract 1 and 6; F17 design 6.1, 12.2 row 3).

Written from the step S4 contract (sections 1, 5, and 6), F17 design section 6.1 and 12.2's
row 3, and the plan after v0.2 (section 4.4 and section 5.2's row S4) before the code exists.
The card table holds five rows: AR2's as before, then TE1, TE3, TE4, and TM2, each with
``skills/principle-test-behavior-not-implementation/SKILL.md`` and the contract's line. A line
that starts with ``to `` gives the sentence ``Apply `<name>` <line>``, with no colon, so the
sentences of TE1, TE4, and TM2 are F17 design 6.1's lines word for word; any other line keeps
``Apply `<name>`: <line>``. The rows apply wherever the engine briefs their task: TE1 at
stage 4; TE3 and TE4 in a feature's test fix, TE3 also in a bug's test fix and in version
tests; TM2 at stage 4, in a feature's test fix, bug PR A, a bug's test fix, version tests, and
a rule's cleanup test fix. TM1, TM7, TE2, TE5, TE6, CR1, and every other task get no card.

Fixtures. ``TableTests`` imports ``troyflow.cards`` from the engine folder; ``ExamViewTests``
imports the exam's ``troyexam.instructions``. The briefs run as subprocesses on
``stops_helpers.brief_project()`` and ``rules_project()``, once with this repository's engine
and once with ``test_cards.empty_copy()``, a copy of the same engine whose table is empty, so
each brief with the card is compared with the same brief without it: the card's absolute POSIX
path ends Read first (before the premise card with ``--premise``), its sentence ends the Task
field (before the premise text), and nothing else changes. Two team briefs run in F05's team
worktree, made by ``teams2_helpers.add_team``. A clone that cannot be built (``rules_project``
checks the template's R rows) fails only the briefs on it, with the reason.

Planted bugs of the step S4 contract (section 6) caught here:

- "The card in TM1's or TE6's brief": ``TableTests.test_rows_are_the_contracts_five``,
  ``test_no_other_task_has_a_row``, and ``UnchangedBriefTests.test_briefs_equal_an_empty_table``
  (TM1 and TE6, with and without ``--premise``).
- "TE3 left out": ``TableTests.test_rows_are_the_contracts_five``, and
  ``CardBriefTests.test_card_ends_read_first``, ``test_sentence_ends_the_task_field``, and
  ``test_brief_is_the_empty_tables_with_the_card`` (TE3's three contexts).
- "A card line with a word changed": ``TableTests.test_rows_are_the_contracts_five``,
  ``test_sentences_are_the_designs_lines``, and ``CardBriefTests.test_sentence_ends_the_task_
  field``.
- "The 'to ' form kept with a colon": ``TableTests.test_sentences_are_the_designs_lines``,
  ``test_a_to_line_takes_no_colon``, and ``CardBriefTests.test_sentence_ends_the_task_field``.
- "The card missing in TM2's bug PR A or version-tests brief": the same three tests of
  ``CardBriefTests`` (contexts "TM2 in bug PR A" and "TM2 in version tests").

On ``origin/main`` (``f5ffcb8``) only ``TableTests.test_other_lines_keep_the_colon`` passes,
because that behavior holds already; every other test fails because the table has no row for
TE1, TE3, TE4, or TM2, the sentence keeps the colon, and the exam does not see the card. With
step S4's ``rule_helpers`` (which asks the rules template for R01 to R26), the briefs on
``rules_project()`` fail there too, so ``UnchangedBriefTests`` fails for TE6 and CR1 in a
rule's cleanup while its other briefs pass.

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_behavior_card.py" -v
"""

import json
import os
import sys
import unittest
from pathlib import Path
from typing import Optional

from flow_helpers import PLUGIN_ROOT, FlowCase, Outcome, Project, parallel, same_path
from stops_helpers import (
    BUG_A, BUG_TEST_FIX, DOCS_UPDATE, RULE_TEST_FIX, TEST_FIX, brief_project, brief_steps,
    engine_module, read_first_items, rules_project, task_field,
)
from teams2_helpers import add_team
from test_cards import (
    ENGINE, PROVE, PROVE_LINE, CardsCase, as_real, brief_args, empty_copy, posix, run_spec,
    run_with,
)

BEHAVIOR = "skills/principle-test-behavior-not-implementation/SKILL.md"
NAME = "principle-test-behavior-not-implementation"
# The rows' lines, word for word from the step S4 contract (section 1); TE4's is TE1's.
TE1_LINE = ("to each test you write, with its plan case's expected result as the contract. In "
            "troy-mode, the design's and the prototypes' texts are the contract: check your "
            "case's own texts exactly, and nothing that another feature adds or owns.")
TE3_LINE = ("to each test the ruling changes, with its plan case's expected result as the "
            "contract. In troy-mode, the design's and the prototypes' texts are the contract: "
            "check your case's own texts exactly, and nothing that another feature adds or owns.")
TM2_LINE = ("to each test of the diff: a test that still passes when its case's expected result "
            "breaks, or that checks a text, a line, or an order its case does not expect, is a "
            "finding. In troy-mode, the design's and the prototypes' texts are the contract.")
# F17 design 6.1's lines after the task's text, word for word, kept apart from the contract's.
DESIGN_TE1 = ("Apply `principle-test-behavior-not-implementation` to each test you write, with its "
              "plan case's expected result as the contract. In troy-mode, the design's and the "
              "prototypes' texts are the contract: check your case's own texts exactly, and "
              "nothing that another feature adds or owns.")
DESIGN_TM2 = ("Apply `principle-test-behavior-not-implementation` to each test of the diff: a test "
              "that still passes when its case's expected result breaks, or that checks a text, "
              "a line, or an order its case does not expect, is a finding. In troy-mode, the "
              "design's and the prototypes' texts are the contract.")
TE3_SENTENCE = f"Apply `{NAME}` {TE3_LINE}"
SENTENCES = {"TE1": DESIGN_TE1, "TE3": TE3_SENTENCE, "TE4": DESIGN_TE1, "TM2": DESIGN_TM2}
CARD_TASKS = ("TE1", "TE3", "TE4", "TM2")
# Each context where a task with the card is briefed: (clone, task, item, title, premise).
CARD_BRIEFS = {
    "TE1 at stage 4": ("briefs", "TE1", "F05", None, False),
    "TE1 at stage 4 with --premise": ("briefs", "TE1", "F05", None, True),
    "TE3 in a feature's test fix": ("briefs", "TE3", "F01", TEST_FIX, False),
    "TE3 in a bug's test fix": ("briefs", "TE3", "B12", BUG_TEST_FIX, False),
    "TE3 in version tests": ("briefs", "TE3", "v0.1", None, False),
    "TE4 in a feature's test fix": ("briefs", "TE4", "F01", TEST_FIX, False),
    "TM2 at stage 4": ("briefs", "TM2", "F05", None, False),
    "TM2 in a feature's test fix": ("briefs", "TM2", "F01", TEST_FIX, False),
    "TM2 in bug PR A": ("briefs", "TM2", "B13", BUG_A, False),
    "TM2 in a bug's test fix": ("briefs", "TM2", "B12", BUG_TEST_FIX, False),
    "TM2 in version tests": ("briefs", "TM2", "v0.1", None, False),
    "TM2 in a rule's cleanup": ("rules", "TM2", "P01", RULE_TEST_FIX, False),
}
# Tasks the contract names as getting no card, in each of their contexts, and a few others.
NO_CARD_BRIEFS = {
    "TM1 at stage 2": ("briefs", "TM1", "F03", None, False),
    "TM1 at stage 2 with --premise": ("briefs", "TM1", "F03", None, True),
    "TM1 in a [docs] side PR": ("briefs", "TM1", "F01", DOCS_UPDATE, False),
    "TE6 in a rule's cleanup": ("rules", "TE6", "P01", RULE_TEST_FIX, False),
    "TE6 in a rule's cleanup with --premise": ("rules", "TE6", "P01", RULE_TEST_FIX, True),
    "TE2 in bug PR A": ("briefs", "TE2", "B13", BUG_A, False),
    "TE5 in version tests": ("briefs", "TE5", "v0.1", None, False),
    "TM7 for the version test plan": ("briefs", "TM7", "v0.1", None, False),
    "CR1 at stage 5": ("briefs", "CR1", "F01", None, False),
    "CR1 in a feature's test fix": ("briefs", "CR1", "F01", TEST_FIX, False),
    "CR1 in bug PR A": ("briefs", "CR1", "B13", BUG_A, False),
    "CR1 in version tests": ("briefs", "CR1", "v0.1", None, False),
    "CR1 in a rule's cleanup": ("rules", "CR1", "P01", RULE_TEST_FIX, False),
    "TM4 at stage 5": ("briefs", "TM4", "F01", None, False),
    "DV2 at stage 5 with --premise": ("briefs", "DV2", "F01", None, True),
}
# The team briefs, in F05's team worktree: a name mapped to the spec, whose clone is unused.
TEAM_BRIEFS = {"TE1 in F05's team": ("briefs", "TE1", "F05", None, False),
               "TM2 in F05's team": ("briefs", "TM2", "F05", None, False)}
_STATE: dict = {}


# ------------------------------------------------------------------ fixtures

def card_path() -> str:
    """The card's absolute POSIX path in this repository, as the engine writes it."""
    return posix(PLUGIN_ROOT / BEHAVIOR)


def clones() -> dict:
    """Builds both clones once; maps each clone's name to None, or to why it cannot be built."""
    if "clones" not in _STATE:
        ready = {}
        for name, make in (("briefs", brief_project), ("rules", rules_project)):
            try:
                make()
                ready[name] = None
            except AssertionError as exc:
                ready[name] = f"the {name} clone cannot be built: {exc}"
        _STATE["clones"] = ready
    return _STATE["clones"]


def run_or_why(engine: Path, spec: tuple) -> Outcome:
    """One brief of ``spec`` with an engine, or a failed outcome that says why its clone is
    missing."""
    why = clones()[spec[0]]
    if why is not None:
        return Outcome(2, "", why, None)
    return run_spec(engine, spec)


def both_engines(specs: dict, empty: Path) -> tuple:
    """Runs each spec with this repository's engine and with the empty-table copy, side by side.

    Returns:
        Two dicts, the repository's outcomes and the copy's, each keyed by the specs' names.
    """
    jobs = [(engine, spec) for engine in (PLUGIN_ROOT / ENGINE, empty / ENGINE)
            for spec in specs.values()]
    outs = parallel(lambda job: run_or_why(*job), jobs)
    count = len(specs)
    return dict(zip(specs, outs[:count])), dict(zip(specs, outs[count:]))


def shared_empty() -> Path:
    """One empty-table copy of this repository's engine for the whole file."""
    if "empty" not in _STATE:
        _STATE["empty"] = empty_copy()
    return _STATE["empty"]


def expected_read_first(entries: list, premise: bool) -> list:
    """Read first entries with the card added: last, or before the premise card."""
    found = list(entries)
    found.insert(len(found) - (1 if premise else 0), card_path())
    return found


def with_card(report: dict, sentence: str, premise_text: Optional[str]) -> dict:
    """The empty table's report with the card added as its row adds it (contract 1).

    Args:
        report: The empty-table copy's report, written with this repository's paths.
        sentence: The card's sentence for the brief's task.
        premise_text: ``troyflow.premise.TEXT`` for a brief run with ``--premise``, else None:
            the card's path and sentence then go before the premise card and the premise
            text, which stay last.

    Returns:
        The report this repository's engine must give.
    """
    premise = premise_text is not None
    head, sep, rest = report["prompt"].partition("\nItem: ")
    if premise and head.endswith(" " + premise_text):
        head = head[:-len(premise_text) - 1] + f" {sentence} {premise_text}"
    else:
        head += " " + sentence
    lines = (head + sep + rest).split("\n")
    end = lines.index("Read first:") + 1 if "Read first:" in lines else len(lines)
    while end < len(lines) and lines[end].startswith("- "):
        end += 1
    lines.insert(end - (1 if premise else 0), f"- {card_path()}")
    return dict(report, read_first=expected_read_first(report["read_first"], premise),
                prompt="\n".join(lines))


def exam_instructions():
    """The exam's ``troyexam.instructions``, imported from ``troy-mode/exam``."""
    folder = str(PLUGIN_ROOT / "troy-mode/exam")
    if folder not in sys.path:
        sys.path.insert(0, folder)
    from troyexam import instructions  # noqa: PLC0415
    return instructions


# ------------------------------------------------------------------ the table

class TableTests(CardsCase):
    """``troyflow.cards``: the five rows and their sentences (contract 1)."""

    @classmethod
    def setUpClass(cls):
        """Imports the module."""
        cls.load_cards()

    def row(self, task: str, path: str, line: str):
        """A Row made by keyword."""
        return self.cards().Row(task=task, path=path, line=line)

    def test_rows_are_the_contracts_five(self):
        """ROWS is exactly AR2's row as before, then TE1, TE3, TE4, and TM2, each with the
        test-behavior card and the contract's line, word for word, in that order."""
        self.assertEqual(self.cards().ROWS, (
            self.row("AR2", PROVE, PROVE_LINE), self.row("TE1", BEHAVIOR, TE1_LINE),
            self.row("TE3", BEHAVIOR, TE3_LINE), self.row("TE4", BEHAVIOR, TE1_LINE),
            self.row("TM2", BEHAVIOR, TM2_LINE)))

    def test_no_other_task_has_a_row(self):
        """Only AR2, TE1, TE3, TE4, and TM2 have rows, one each; TM1, TM7, TE2, TE5, TE6, and
        CR1 have none."""
        cards = self.cards()
        self.assertEqual(sorted(row.task for row in cards.ROWS),
                         ["AR2", "TE1", "TE3", "TE4", "TM2"])
        for task in ("TM1", "TM7", "TE2", "TE5", "TE6", "CR1"):
            with self.subTest(task=task):
                self.assertEqual(cards.rows_for(task), [])

    def test_the_card_is_in_the_plugin(self):
        """The card's ``SKILL.md`` ships with tstack, so TE1, TE3, TE4, and TM2 have no
        ``card:`` problem, and each row's absolute path is the card's in this repository."""
        cards = self.cards()
        self.assertTrue((PLUGIN_ROOT / BEHAVIOR).is_file(), BEHAVIOR)
        for task in CARD_TASKS:
            with self.subTest(task=task):
                self.assertEqual(cards.problems(task), [])
                rows = cards.rows_for(task)
                self.assertEqual([row.path for row in rows], [BEHAVIOR])
                found = cards.absolute(rows[0])
                self.assertTrue(same_path(found, PLUGIN_ROOT / BEHAVIOR), found)
                self.assertNotIn("\\", found)
                self.assertTrue(os.path.isabs(found), found)

    def test_sentences_are_the_designs_lines(self):
        """TE1's and TE4's sentences are F17 design 6.1's TE1 line and TM2's its TM2 line, word
        for word; TE3's is ``Apply `<name>` `` and its line: no colon after the name."""
        cards = self.cards()
        for task in CARD_TASKS:
            with self.subTest(task=task):
                rows = cards.rows_for(task)
                self.assertEqual(len(rows), 1, rows)
                self.assertEqual(cards.sentence(rows[0]), SENTENCES[task])
                self.assertNotIn(f"`{NAME}`:", cards.sentence(rows[0]))

    def test_a_to_line_takes_no_colon(self):
        """A line that starts with ``to `` gives ``Apply `<name>` <line>``: a space, no colon."""
        cards = self.cards()
        row = self.row("TE1", "skills/principle-x/SKILL.md", "to the design file.")
        self.assertEqual(cards.sentence(row), "Apply `principle-x` to the design file.")

    def test_other_lines_keep_the_colon(self):
        """AR2's row, a line that starts with another word, and one that starts with "to" but
        not "to ", keep ``Apply `<name>`: <line>``."""
        cards = self.cards()
        self.assertEqual(cards.sentence(cards.rows_for("AR2")[0]),
                         "Apply `principle-prove-it-works`: " + PROVE_LINE)
        for line in ("Apply it to the design file.", "today's checks run first."):
            with self.subTest(line=line):
                row = self.row("TE1", "skills/principle-x/SKILL.md", line)
                self.assertEqual(cards.sentence(row), f"Apply `principle-x`: {line}")


class ExamViewTests(unittest.TestCase):
    """The role exam's instruction set holds the card, which ``cards.py`` names (F17 design 5)."""

    def test_the_card_joins_the_instruction_set(self):
        """``named_skills`` and ``instruction_files`` of this repository hold the card's
        folder and its ``SKILL.md``."""
        instructions = exam_instructions()
        tree = instructions.FolderTree(PLUGIN_ROOT)
        self.assertIn("skills/principle-test-behavior-not-implementation/",
                      instructions.named_skills(tree))
        self.assertIn(BEHAVIOR, instructions.instruction_files(tree))


# ------------------------------------------------------------------ the briefs

class CardBriefTests(FlowCase):
    """Each brief of TE1, TE3, TE4, and TM2, in every context of contract 1, against the same
    brief of the empty-table copy."""

    @classmethod
    def setUpClass(cls):
        """Runs every brief with both engines, side by side, and the two team briefs."""
        empty = shared_empty()
        cls.empty_root = empty
        cls.real, cls.old = both_engines(CARD_BRIEFS, empty)
        project = Project(brief_steps())
        tree = add_team(project, "F05")
        jobs = [(engine, spec) for engine in (PLUGIN_ROOT / ENGINE, empty / ENGINE)
                for spec in TEAM_BRIEFS.values()]
        outs = parallel(lambda job: run_with(job[0], brief_args(job[1], tree), project.tmp),
                        jobs)
        count = len(TEAM_BRIEFS)
        cls.team_real = dict(zip(TEAM_BRIEFS, outs[:count]))
        cls.team_old = dict(zip(TEAM_BRIEFS, outs[count:]))
        try:
            cls.premise_text = engine_module("premise").TEXT
        except AssertionError:
            cls.premise_text = None

    def pair(self, name: str, team: bool = False) -> tuple:
        """This repository's report and the empty table's, both with this repository's paths."""
        real, old = (self.team_real, self.team_old) if team else (self.real, self.old)
        return (self.report_of(real[name], 0, "brief"),
                as_real(self.report_of(old[name], 0, "brief"), self.empty_root))

    def spec_of(self, name: str) -> tuple:
        """The spec of a brief or a team brief."""
        return CARD_BRIEFS.get(name) or TEAM_BRIEFS[name]

    def premise_of(self, name: str) -> Optional[str]:
        """The premise text for a brief run with ``--premise``, else None."""
        if not self.spec_of(name)[4]:
            return None
        if self.premise_text is None:
            self.fail("troyflow.premise cannot be imported")
        return self.premise_text

    def test_card_ends_read_first(self):
        """Read first is the empty table's, then the card's absolute POSIX path, once, in the
        report and in the prompt; with ``--premise``, the premise card stays last."""
        for name in CARD_BRIEFS:
            with self.subTest(brief=name):
                real, old = self.pair(name)
                premise = self.spec_of(name)[4]
                self.assertEqual(real["read_first"],
                                 expected_read_first(old["read_first"], premise))
                self.assertEqual(read_first_items(real["prompt"]),
                                 expected_read_first(read_first_items(old["prompt"]), premise))
                self.assertEqual(real["read_first"].count(card_path()), 1)

    def test_sentence_ends_the_task_field(self):
        """The Task field is the empty table's, then one space and the task's sentence, once;
        with ``--premise``, the premise text stays last, after the sentence."""
        for name in CARD_BRIEFS:
            with self.subTest(brief=name):
                real, old = self.pair(name)
                task = self.spec_of(name)[1]
                field, before = task_field(real["prompt"]), task_field(old["prompt"])
                text = self.premise_of(name)
                if text is None:
                    self.assertEqual(field, f"{before} {SENTENCES[task]}")
                else:
                    self.assertTrue(before.endswith(" " + text), before[-300:])
                    self.assertEqual(field, f"{before[:-len(text) - 1]} {SENTENCES[task]} {text}")
                self.assertEqual(real["prompt"].count(SENTENCES[task]), 1)
                self.assertNotIn(f"`{NAME}`:", real["prompt"])

    def test_brief_is_the_empty_tables_with_the_card(self):
        """The whole report, the prompt included, is the empty table's with the card's path in
        Read first and its sentence in the Task field: nothing else changes."""
        for name in CARD_BRIEFS:
            with self.subTest(brief=name):
                real, old = self.pair(name)
                task = self.spec_of(name)[1]
                self.assertEqual(real, with_card(old, SENTENCES[task], self.premise_of(name)))

    def test_team_brief_keeps_the_plugin_path(self):
        """In F05's team worktree, TE1's and TM2's briefs are the empty table's with the card
        at the plugin's absolute POSIX path, not rewritten into the worktree."""
        for name in TEAM_BRIEFS:
            with self.subTest(brief=name):
                real, old = self.pair(name, team=True)
                self.assertIn("team", real)
                self.assertEqual(real["read_first"][-1], card_path())
                task = self.spec_of(name)[1]
                self.assertEqual(real, with_card(old, SENTENCES[task], None))


class UnchangedBriefTests(FlowCase):
    """TM1, TE6, TE2, TE5, TM7, CR1, and a few other tasks get no card: each brief equals the
    empty table's, whatever this repository's table holds (contract 1)."""

    @classmethod
    def setUpClass(cls):
        """Runs every brief with both engines, side by side."""
        cls.empty_root = shared_empty()
        cls.real, cls.old = both_engines(NO_CARD_BRIEFS, cls.empty_root)

    def test_briefs_equal_an_empty_table(self):
        """The same exit code and the same report, its prompt included; no brief names the
        test-behavior card."""
        for name in NO_CARD_BRIEFS:
            with self.subTest(brief=name):
                real = self.report_of(self.real[name], 0, "brief")
                old = as_real(self.report_of(self.old[name], 0, "brief"), self.empty_root)
                self.assertEqual(real, old)
                self.assertNotIn(NAME, json.dumps(real))


if __name__ == "__main__":
    unittest.main()
