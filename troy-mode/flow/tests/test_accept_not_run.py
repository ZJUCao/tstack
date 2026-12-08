"""accept-version with ``--not-run`` and the notes in both languages (R29; step S8 contract 1,
2.1 to 2.3, and 2.5).

Written from the step S8 contract, tstack issue #150, and the plan after v0.2 (section 4.8, the
S8 rows of 5.1 and 5.2) before the code. The fixture's v0.2 plan (``not_run_helpers``) has
Troy's scenarios v0.2-S16, v0.2-S17, v0.2-S18 (section 2) and v0.2-S19 (section 3), and
Claude's v0.2-S01 and v0.2-S20. Each case runs in its own clone; the plan, its mirror, and both
requirements files are kept byte for byte before and after.

Covered:

- Step S8 contract 1: the command line. Both notes options are required, ``--not-run`` is
  required without ``--device-test``, ``--ran`` needs ``--device-test``, ``--device-test`` needs
  ``--ran`` and refuses ``--not-run``: each exit 2 with nothing written (``UsageTests``).
- Step S8 contract 2.1: ``--not-run`` split at commas, parts stripped, empty parts dropped;
  ``none`` in any case alone; ``none`` with an ID, a value with no part, a Claude scenario, and
  an ID that is not one of Troy's scenarios of the version are refused (exit 1, nothing
  written); IDs written with the plan's spelling, once each, in the plan's order
  (``NotRunTests``).
- Step S8 contract 2.2: the Chinese cell from ``--notes-zh-file``; empty, ``none``, ``无``, and
  ``-`` in any case are no notes (``None``, ``无``); notes in one language only refused
  (``NotesTests``).
- Step S8 contract 2.3: the Result cells in both languages (``NotRunTests``).
- Step S8 contract 2.5: ``mode``, ``not_run``, ``statuses``, ``requirements``, and ``changed`` for
  an acceptance with scenarios not run (``NotRunTests.test_report_names_the_scenarios_not_run``);
  the case without (``none``) is in ``test_accept_statuses.py``.

Planted bugs of step S8 contract 10 caught here:

- (1) statuses raised with a scenario unrun:
  ``NotRunTests.test_statuses_stay_while_a_scenario_is_unrun``.
- (2) the Chinese notes copied from the English: ``NotesTests.test_chinese_cell_is_the_chinese_
  file``.
- (5) a Claude scenario accepted in ``--not-run``: ``NotRunTests.test_claude_scenarios_are_
  refused``.
- (16) the Chinese Result with the English words or ``, ``: ``NotRunTests.test_chinese_result_
  uses_chinese_words_and_separators``.
- (17) ``none`` mixed with IDs accepted: ``NotRunTests.test_none_mixed_with_ids_is_refused``.
- (18) notes in one language accepted: ``NotesTests.test_notes_in_one_language_are_refused``.

On ``origin/main`` (``098d959``) every test fails but one: ``accept-version`` there knows
neither ``--notes-zh-file`` nor ``--not-run`` and exits 2 on them, so each run that must exit 0
or 1 exits 2, and ``UsageTests.test_usage_errors_exit_two_and_write_nothing`` fails on its
control run. ``UsageTests.test_bad_tag_or_date_exits_two`` passes there by design (step S8
contract 1.4 and 11): a bad ``--tag`` or ``--date`` is exit 2 today and stays exit 2.

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p test_accept_not_run.py -v
"""

import unittest

from flow_helpers import FlowCase, Project, base_step, parallel
from not_run_helpers import (
    DAY, EN2, SCENARIOS2_EN, SCENARIOS2_ZH, TAG2, WATCHED, ZH2, accept_runs,
    plan2_pair, plan2_text, s8_files, snapshot, texts,
)

NOTES_EN = "Works on my laptop.\n\nThe phone is slow | sometimes.  \n"
NOTES_ZH = "笔记本上能用。\n\n手机 | 有时慢。  \n"
CELL_EN = "Works on my laptop. The phone is slow \\| sometimes."
CELL_ZH = "笔记本上能用。 手机 \\| 有时慢。"
# Section 2 with v0.2-S18 before v0.2-S17: the plan's order is not the sorted order.
SWAPPED = ((SCENARIOS2_EN[0], SCENARIOS2_EN[1], SCENARIOS2_EN[3], SCENARIOS2_EN[2]),
           (SCENARIOS2_ZH[0], SCENARIOS2_ZH[1], SCENARIOS2_ZH[3], SCENARIOS2_ZH[2]))


def acceptance(not_run: str = "none", tag: str = TAG2, day: str = DAY) -> list:
    """The options of an acceptance, without the notes options."""
    return ["--tag", tag, "--not-run", not_run, "--date", day]


def accepted_plan(result_en: str, result_zh: str, notes_en: str = "Fine.",
                  notes_zh: str = "很好。", day: str = DAY, scenarios=None) -> dict:
    """v0.2's plan pair after a first acceptance on ``day`` (0.1 to 1.0), from the fixture's."""
    en, zh = scenarios if scenarios is not None else (None, None)
    return {EN2: plan2_text("en", "1.0", f"Accepted by Troy on {day}", day,
                            [(day, result_en, notes_en)],
                            [("1.0", day, f"Accepted by Troy as {TAG2}.")], en),
            ZH2: plan2_text("zh-CN", "1.0", f"Troy 已于 {day} 验收", day,
                            [(day, result_zh, notes_zh)],
                            [("1.0", day, f"Troy 验收为 {TAG2}。")], zh)}


def names(problems, text: str) -> bool:
    """Whether one problem sentence holds the text, compared without regard to case."""
    return any(text.lower() in str(problem).lower() for problem in problems)


class UsageTests(FlowCase):
    """Step S8 contract 1: usage errors exit 2 and write nothing."""

    def test_usage_errors_exit_two_and_write_nothing(self):
        """A missing notes option, a missing ``--not-run``, ``--ran`` without ``--device-test``,
        ``--device-test`` without ``--ran`` or with ``--not-run``: exit 2, no file changed; the
        full command line then exits 0 (the control)."""
        project = Project([base_step(s8_files())])
        en, zh = project.tmp / "notes.txt", project.tmp / "notes.zh-CN.txt"
        en.write_bytes(b"Fine.\n")
        zh.write_bytes("很好。\n".encode("utf-8"))
        notes = ["--notes-file", str(en), "--notes-zh-file", str(zh)]
        day = ["--date", DAY]
        cases = {
            "no --notes-zh-file": ["--tag", TAG2, "--notes-file", str(en), "--not-run", "none",
                                   *day],
            "no --notes-file": ["--tag", TAG2, "--notes-zh-file", str(zh), "--not-run", "none",
                                *day],
            "no --not-run": ["--tag", TAG2, *notes, *day],
            "--ran without --device-test": ["--tag", TAG2, *notes, "--not-run", "none",
                                            "--ran", "v0.2-S17", *day],
            "--ran alone": ["--tag", TAG2, *notes, "--ran", "v0.2-S17", *day],
            "--device-test without --ran": ["--tag", TAG2, *notes, "--device-test", *day],
            "--device-test with --not-run": ["--tag", TAG2, *notes, "--device-test", "--ran",
                                             "v0.2-S17", "--not-run", "v0.2-S18", *day],
        }
        before = snapshot(project)
        outs = parallel(lambda n: project.run("accept-version", *cases[n]), list(cases))
        for name, out in zip(cases, outs):
            with self.subTest(case=name):
                self.assert_exit(out, 2)
        self.assertEqual(snapshot(project), before)
        control = project.run("accept-version", "--tag", TAG2, *notes, "--not-run", "none",
                              *day)
        self.report_of(control, 0, "accept-version")

    def test_bad_tag_or_date_exits_two(self):
        """A tag that is not ``vMAJOR.MINOR.PATCH`` or a bad date: exit 2, nothing written.
        Passes on ``origin/main`` by design: today's exit 2 stays (contract 1.4)."""
        project = Project([base_step(s8_files())])
        en, zh = project.tmp / "notes.txt", project.tmp / "notes.zh-CN.txt"
        en.write_bytes(b"Fine.\n")
        zh.write_bytes("很好。\n".encode("utf-8"))
        notes = ["--notes-file", str(en), "--notes-zh-file", str(zh), "--not-run", "none"]
        cases = {
            "tag without the patch": ["--tag", "v0.2", *notes, "--date", DAY],
            "tag without v": ["--tag", "0.2.0", *notes, "--date", DAY],
            "tag with a leading zero": ["--tag", "v02.0.0", *notes, "--date", DAY],
            "bad date": ["--tag", TAG2, *notes, "--date", "01/12/2026"],
        }
        before = snapshot(project)
        outs = parallel(lambda n: project.run("accept-version", *cases[n]), list(cases))
        for name, out in zip(cases, outs):
            with self.subTest(case=name):
                self.assert_exit(out, 2)
        self.assertEqual(snapshot(project), before)


# Accepted cases: the --not-run value, the IDs written, and the plan's section 2 order.
WRITTEN = {
    "ids": ("v0.2-s19, V0.2-S17,,v0.2-S17 , v0.2-S18", ["v0.2-S17", "v0.2-S18", "v0.2-S19"],
            None),
    "one id": ("v0.2-S16", ["v0.2-S16"], None),
    "plan order": ("v0.2-S17,v0.2-S18", ["v0.2-S18", "v0.2-S17"], SWAPPED),
}
# Refused cases: the --not-run value and the text a problem must name (None: any problem).
REFUSED = {
    "none and an id": ("none,v0.2-S17", None),
    "an id and None": ("v0.2-S17, None", None),
    "no part": (",", None),
    "Claude's scenario": ("v0.2-S01", "v0.2-S01"),
    "Claude's performance case": ("v0.2-S17,v0.2-S20", "v0.2-S20"),
    "unknown ID": ("v0.2-S42", "v0.2-S42"),
    "another version's ID": ("v0.1-S02", "v0.1-S02"),
    "not an ID": ("later", "later"),
}


class NotRunTests(FlowCase):
    """Step S8 contract 2.1, 2.3, and 2.5: ``--not-run`` and the Result cells."""

    @classmethod
    def setUpClass(cls):
        """Runs every case side by side, each in its own clone."""
        cases = {name: {"args": acceptance(value),
                        "base": s8_files(plan=plan2_pair(scenarios=order)) if order else None}
                 for name, (value, _, order) in WRITTEN.items()}
        cases["none any case"] = {"args": acceptance(" NONE ")}
        cases.update({name: {"args": acceptance(value)} for name, (value, _) in REFUSED.items()})
        cls.runs = accept_runs(cases)

    def written(self, name: str) -> dict:
        """A case's files after a run that must exit 0."""
        self.report_of(self.runs[name].out, 0, "accept-version")
        return texts(self.runs[name])

    def assert_refused(self, name: str, text=None) -> None:
        """Exit 1, ``ok`` false, a problem (naming the text), and no file changed."""
        run = self.runs[name]
        report = self.report_of(run.out, 1, "accept-version")
        self.assertNotEqual(report["problems"], [], run.out.describe())
        if text is not None:
            self.assertTrue(names(report["problems"], text), report["problems"])
        self.assertEqual(run.after, run.before)

    def test_ids_in_plan_spelling_once_in_plan_order(self):
        """The English plan as a first acceptance leaves it, with the Result ``Accepted as
        v0.2.0; not run: <IDs>``: case and spaces of the value ignored, empty parts dropped,
        each ID once, in the plan's order (v0.2-S18 before v0.2-S17 when the plan lists it
        first)."""
        for name, (_, ids, order) in WRITTEN.items():
            with self.subTest(case=name):
                found = self.written(name)
                result = f"Accepted as {TAG2}; not run: {', '.join(ids)}"
                expected = accepted_plan(result, "", scenarios=order)
                self.assertEqual(found[EN2], expected[EN2])

    def test_chinese_result_uses_chinese_words_and_separators(self):
        """Planted bug 16: the mirror's Result is ``已验收为 v0.2.0；没有运行：<IDs joined with 、>``,
        with no English words and no ``, ``."""
        for name, (_, ids, order) in WRITTEN.items():
            with self.subTest(case=name):
                found = self.written(name)
                result = f"已验收为 {TAG2}；没有运行：{'、'.join(ids)}"
                self.assertEqual(found[ZH2], accepted_plan("", result, scenarios=order)[ZH2])
                row = [line for line in found[ZH2].split("\n") if line.startswith(f"| {DAY} |")]
                self.assertEqual(len(row), 1, found[ZH2])
                for english in ("Accepted", "not run", ", "):
                    self.assertNotIn(english, row[0])

    def test_statuses_stay_while_a_scenario_is_unrun(self):
        """Planted bug 1: with any scenario not run, both requirements files stay byte for
        byte, though the tag is v0.2's first tag."""
        for name in WRITTEN:
            with self.subTest(case=name):
                run = self.runs[name]
                self.report_of(run.out, 0, "accept-version")
                for rel in WATCHED[2:]:
                    self.assertEqual(run.after[rel], run.before[rel], rel)

    def test_report_names_the_scenarios_not_run(self):
        """``mode`` acceptance, ``not_run`` the IDs written, ``statuses`` [], ``requirements``
        null, and ``changed`` the plan and its mirror only, with today's keys."""
        report = self.report_of(self.runs["ids"].out, 0, "accept-version")
        self.assertEqual(report.get("mode"), "acceptance")
        self.assertEqual(report.get("not_run"), ["v0.2-S17", "v0.2-S18", "v0.2-S19"])
        self.assertEqual(report.get("statuses"), [])
        self.assertIn("requirements", report)
        self.assertIsNone(report["requirements"])
        self.assertEqual(report.get("changed"), [EN2, ZH2])
        self.assertEqual((report.get("tag"), report.get("plan"), report.get("mirror"),
                          report.get("version"), report.get("updated")),
                         (TAG2, EN2, ZH2, {"from": "0.1", "to": "1.0"}, DAY))

    def test_none_any_case_has_todays_form(self):
        """`` NONE `` means every scenario ran: the Result is ``Accepted as v0.2.0`` (``已验收为
        v0.2.0``), today's form, and ``not_run`` is []."""
        found = self.written("none any case")
        expected = accepted_plan(f"Accepted as {TAG2}", f"已验收为 {TAG2}")
        self.assertEqual((found[EN2], found[ZH2]), (expected[EN2], expected[ZH2]))
        report = self.runs["none any case"].out.report
        self.assertEqual(report.get("not_run"), [])

    def test_none_mixed_with_ids_is_refused(self):
        """Planted bug 17: ``none,v0.2-S17`` and ``v0.2-S17, None``: exit 1, nothing written."""
        for name in ("none and an id", "an id and None"):
            with self.subTest(case=name):
                self.assert_refused(name)

    def test_value_with_no_part_is_refused(self):
        """``,`` names neither ``none`` nor an ID: exit 1, nothing written."""
        self.assert_refused("no part")

    def test_claude_scenarios_are_refused(self):
        """Planted bug 5: v0.2-S01 (section 2) and v0.2-S20 (section 3) are Claude's: exit 1,
        a problem names the ID, nothing written."""
        for name in ("Claude's scenario", "Claude's performance case"):
            with self.subTest(case=name):
                self.assert_refused(name, REFUSED[name][1])

    def test_ids_not_troys_are_refused(self):
        """An ID the plan does not have, another version's ID, and a word that is no ID:
        exit 1, a problem names it, nothing written."""
        for name in ("unknown ID", "another version's ID", "not an ID"):
            with self.subTest(case=name):
                self.assert_refused(name, REFUSED[name][1])


class NotesTests(FlowCase):
    """Step S8 contract 2.2: the notes in both languages."""

    CASES = {
        "different": (NOTES_EN, NOTES_ZH, (CELL_EN, CELL_ZH)),
        "both empty": ("", " \n\n", ("None", "无")),
        "no-notes words": ("NONE\n", "无\n", ("None", "无")),
        "dash and None": ("-\n", "None", ("None", "无")),
        "English only": ("Fine.\n", "", None),
        "Chinese only": ("", "很好。\n", None),
        "Chinese 无": ("Fine.", "无", None),
        "English dash": (" - ", "很好。", None),
    }

    @classmethod
    def setUpClass(cls):
        """Runs every case side by side with one scenario not run, so the requirements stay."""
        cls.runs = accept_runs({name: {"args": acceptance("v0.2-S17"), "en": en, "zh": zh}
                                for name, (en, zh, _) in cls.CASES.items()})

    def cells(self, name: str) -> tuple:
        """The notes cells of the new row in the plan and in its mirror."""
        self.report_of(self.runs[name].out, 0, "accept-version")
        found = texts(self.runs[name])
        rows = []
        for rel in (EN2, ZH2):
            lines = [line for line in found[rel].split("\n") if line.startswith(f"| {DAY} |")]
            self.assertEqual(len(lines), 1, found[rel])
            rows.append(lines[0])
        return tuple(rows)

    def expected(self, name: str) -> tuple:
        """The new rows the case must give."""
        cell_en, cell_zh = self.CASES[name][2]
        return (f"| {DAY} | Accepted as {TAG2}; not run: v0.2-S17 | {cell_en} |",
                f"| {DAY} | 已验收为 {TAG2}；没有运行：v0.2-S17 | {cell_zh} |")

    def test_chinese_cell_is_the_chinese_file(self):
        """Planted bug 2: different texts in the two files: each cell is its own file's text,
        made one line with ``|`` escaped."""
        self.assertEqual(self.cells("different"), self.expected("different"))

    def test_both_empty_are_none(self):
        """Both files empty (or white space): ``None`` and ``无``."""
        self.assertEqual(self.cells("both empty"), self.expected("both empty"))

    def test_no_notes_words_any_case(self):
        """``NONE`` with ``无``, and ``-`` with ``None``: no notes in either language."""
        for name in ("no-notes words", "dash and None"):
            with self.subTest(case=name):
                self.assertEqual(self.cells(name), self.expected(name))

    def test_notes_in_one_language_are_refused(self):
        """Planted bug 18: notes in one language only (the other empty, ``无``, or ``-``):
        exit 1, a problem, and no file changed."""
        for name in ("English only", "Chinese only", "Chinese 无", "English dash"):
            with self.subTest(case=name):
                run = self.runs[name]
                report = self.report_of(run.out, 1, "accept-version")
                self.assertNotEqual(report["problems"], [])
                self.assertEqual(run.after, run.before)


if __name__ == "__main__":
    unittest.main()
