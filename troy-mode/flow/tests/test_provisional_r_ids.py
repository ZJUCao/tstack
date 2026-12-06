"""Provisional R IDs for AR6 (D302, tstack #145 fault 3; plan after v0.2, 4.5).

Written from the plan after v0.2 (section 4.5, "#145 fault 3", the S5 row of section 5.2, and
D302), tstack issue #145's fault 3, and the step S5 contract (contract 8) before the code
exists. A retrospective can pick several rules for every project, so ``brief --task AR6``
takes any R ID from the next free one on: the next R ID and every higher one are provisional,
and the Task then ends, right after today's R sentence, with "<ID> is a provisional ID for this
proposal; tstack gives the rule its ID when it builds it." An R ID that is in the rules table is
briefed as today, without that sentence, and an R ID below the next one that is not in the table
(a gap) is refused. ``--title`` stays refused, and ``rule-id``'s ``next_r_id`` does not change.

Black-box: ``troy_flow.py brief`` and ``rule-id`` run as subprocesses on clones whose
``docs/rules.md`` on ``origin/main`` holds chosen R rows, written here rather than read from the
rules template, so that these tests do not depend on the template's rows:

- ``gap``: R01 to R24 and R26 (the shape before step S4), so the next R ID is R27 and R25 is a
  gap, as in the contract's example;
- ``s6``: R01 to R27, R30, and R31 (the template's rows since step S6, step S6 contract 9; R01
  to R26, R30, and R31 after step S5), so the next R ID stays R32 and R28 and R29 are the
  gaps.

Planted bugs of plan 5.2 (row S5) caught here:

- "a gap below the next R ID accepted": ``ProvisionalIdTests.test_gap_is_refused``.
- "the provisional sentence on an existing rule": ``ProvisionalIdTests.test_existing_rule_has_
  no_sentence``.

Other slips these tests catch:

- only the next R ID taken, or the sentence missing on a higher ID (``R<k+3>``, a three-digit
  ID): ``ProvisionalIdTests.test_next_and_later_ids_are_provisional``;
- the sentence naming the next R ID instead of the item's own: the same test (R29, R100);
- the sentence before today's R sentence, or today's R sentence changed for a provisional ID:
  the same test, which compares with the brief of an existing R rule;
- a refusal that does not say "or a later one": ``test_gap_is_refused``;
- ``next_r_id`` moved past a provisional ID: ``RuleIdTests``.

On ``origin/main`` (``eb89d33``) these pass by design, because today's behavior already matches
the sources: ``ProvisionalIdTests.test_existing_rule_has_no_sentence`` and
``test_title_is_still_refused``, and ``RuleIdTests``. ``test_next_and_later_ids_are_provisional``
and ``test_gap_is_refused`` fail there: today only the next R ID is briefed, without the
sentence, and a refusal names only the next R ID.

Step S6 (step S6 contract 9; tstack #148) adds R27 to the template, so the second table became
``s6``: R27 is an existing rule there, and R28 and R29 the gaps. The tables are written here, so
on ``origin/main`` (``b498ad4``) every test of this module passes, by design.

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_provisional_r_ids.py" -v
"""

import unittest
from dataclasses import dataclass

from flow_helpers import Fakes, FlowCase, Project, parallel
from rule_helpers import DEFAULT_RULES, SEED_DATE, rules_step
from stops_helpers import task_field

PROVISIONAL = (" {item} is a provisional ID for this proposal; tstack gives the rule its ID when "
               "it builds it.")
GAP_PROBLEM = ("{item} is neither an R rule of docs/rules.md on origin/main nor the next R ID, "
               "{next}, or a later one.")


@dataclass(frozen=True)
class RRow:
    """One R row of a rules table, in both languages, in the template's six columns."""

    id: str

    def en_row(self) -> str:
        """The English row."""
        return (f"| {self.id} | Rule {self.id} of troy-mode. | Process | troy-mode | troy-mode "
                f"| {SEED_DATE} |")

    def zh_row(self) -> str:
        """The Chinese row."""
        return (f"| {self.id} | troy-mode 的规则 {self.id}。 | 流程 | troy-mode | troy-mode "
                f"| {SEED_DATE} |")


def r_ids(numbers) -> tuple:
    """R rows for the given numbers, in order."""
    return tuple(RRow(f"R{n:02d}") for n in numbers)


TABLES = {
    "gap": r_ids([*range(1, 25), 26]),
    "s6": r_ids([*range(1, 28), 30, 31]),
}
_PROJECTS: dict = {}
_FAKES: list = []


def shared_fakes() -> Fakes:
    """One set of fakes, gh failing on every call, for every run: AR6's Task names the fake
    mamba's path in its run prefix, so briefs compared word for word must share it."""
    if not _FAKES:
        _FAKES.append(Fakes(fail=True))
    return _FAKES[0]


def shared(name: str) -> Project:
    """The clone of one table, with the P rows P01 to P03 after its R rows, built on first use."""
    if name not in _PROJECTS:
        rows = TABLES[name] + tuple(DEFAULT_RULES)
        _PROJECTS[name] = Project([rules_step(rows, rules_kwargs={"with_r_rows": False})])
    return _PROJECTS[name]


def run(case):
    """Runs ``brief --task AR6 --item <ID> [--title <title>]`` or ``rule-id`` on a clone.

    Args:
        case: ``(clone name, item, title or None)``, or ``(clone name, "rule-id")``.

    Returns:
        The outcome.
    """
    if case[1] == "rule-id":
        return shared(case[0]).run("rule-id", fakes=shared_fakes())
    name, item, title = case
    args = ["brief", "--task", "AR6", "--item", item] + (["--title", title] if title else [])
    return shared(name).run(*args, fakes=shared_fakes())


def run_all(cases: dict) -> dict:
    """Runs the cases side by side, after building their clones and the fakes."""
    shared_fakes()
    parallel(shared, sorted({case[0] for case in cases.values()}))
    return dict(zip(cases, parallel(run, list(cases.values()))))


class ProvisionalIdTests(FlowCase):
    """AR6 on an R ID (step S5 contract 8; D302)."""

    @classmethod
    def setUpClass(cls):
        """Every AR6 brief side by side."""
        cls.cases = {
            ("gap", "R27"): ("gap", "R27", None),
            ("gap", "R29"): ("gap", "R29", None),
            ("gap", "R100"): ("gap", "R100", None),
            ("gap", "R26"): ("gap", "R26", None),
            ("gap", "R03"): ("gap", "R03", None),
            ("gap", "R25"): ("gap", "R25", None),
            ("s6", "R32"): ("s6", "R32", None),
            ("s6", "R34"): ("s6", "R34", None),
            ("s6", "R30"): ("s6", "R30", None),
            ("s6", "R31"): ("s6", "R31", None),
            ("s6", "R26"): ("s6", "R26", None),
            ("s6", "R27"): ("s6", "R27", None),
            ("s6", "R28"): ("s6", "R28", None),
            ("s6", "R29"): ("s6", "R29", None),
            ("titled", "R27"): ("gap", "R27", "[docs] Change the architecture for R27"),
            ("titled", "R29"): ("gap", "R29", "[docs] Change the architecture for R29"),
        }
        cls.outs = run_all(cls.cases)

    def field(self, key) -> str:
        """The Task field of a brief with exit 0, after checking the report's keys."""
        report = self.report_of(self.outs[key], 0, "brief")
        self.assertEqual((report["task"], report["role"], report["item"], report["stage"],
                          report["title"]), ("AR6", "architect", key[1], None, None))
        return task_field(report["prompt"])

    def test_next_and_later_ids_are_provisional(self):
        """The next R ID and later ones, a three-digit one too: the Task is today's R sentence for
        the item, as an existing R rule's brief has it, followed by the provisional sentence with
        the item's own ID, once."""
        for table, base, items in (("gap", "R26", ("R27", "R29", "R100")),
                                   ("s6", "R30", ("R32", "R34"))):
            for item in items:
                with self.subTest(table=table, item=item):
                    want = (self.field((table, base)).replace(base, item)
                            + PROVISIONAL.format(item=item))
                    field = self.field((table, item))
                    self.assertEqual(field, want)
                    self.assertEqual(field.count("provisional"), 1, field)

    def test_existing_rule_has_no_sentence(self):
        """Planted bug "the provisional sentence on an existing rule": an R ID in the table, below
        a gap or above it, is briefed as today, without the sentence."""
        for key in (("gap", "R26"), ("gap", "R03"), ("s6", "R30"), ("s6", "R31"),
                    ("s6", "R26"), ("s6", "R27")):
            with self.subTest(table=key[0], item=key[1]):
                field = self.field(key)
                self.assertIn(f"as {key[1]} of troy-mode's rules", field)
                self.assertNotIn("provisional", field)

    def test_gap_is_refused(self):
        """Planted bug "a gap below the next R ID accepted": an R ID below the next one that is
        not in the table exits 1 with exactly the contract's problem."""
        for key, following in ((("gap", "R25"), "R27"), (("s6", "R28"), "R32"),
                               (("s6", "R29"), "R32")):
            with self.subTest(table=key[0], item=key[1]):
                report = self.report_of(self.outs[key], 1, "brief")
                self.assertEqual(report["problems"],
                                 [GAP_PROBLEM.format(item=key[1], next=following)])
                self.assertFalse(report.get("prompt"))

    def test_title_is_still_refused(self):
        """``--title`` with an R ID, the next one or a later one, exits 1 as today."""
        for key in (("titled", "R27"), ("titled", "R29")):
            with self.subTest(item=key[1]):
                report = self.report_of(self.outs[key], 1, "brief")
                self.assertNotEqual(report["problems"], [])
                self.assertFalse(report.get("prompt"))


class RuleIdTests(FlowCase):
    """``rule-id``'s ``next_r_id`` is unchanged (step S5 contract 8)."""

    def test_next_r_id_follows_the_highest_r_row(self):
        """The gap table gives R27, and the S6 table R32: a gap below the highest row is not
        filled."""
        outs = run_all({"gap": ("gap", "rule-id"), "s6": ("s6", "rule-id")})
        for name, want in (("gap", "R27"), ("s6", "R32")):
            with self.subTest(table=name):
                self.assertEqual(self.report_of(outs[name], 0, "rule-id")["next_r_id"], want)


if __name__ == "__main__":
    unittest.main()
