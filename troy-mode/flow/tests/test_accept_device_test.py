"""accept-version --device-test: the later device test (R29; step S8 contract 3).

Written from the step S8 contract, tstack issue #150, and the plan after v0.2 (section 4.8)
before the code. The fixture's v0.2 plan on ``origin/main`` and in the working tree (the same
file, so either reading gives the same list) holds the acceptance ``Accepted as v0.2.0; not
run: v0.2-S17, v0.2-S18, v0.2-S19`` at version 1.0; the second fixture adds a first device test
that ran v0.2-S17 (version 1.1). Each case runs in its own clone; the plan, its mirror, and both
requirements files are kept byte for byte before and after.

Covered (step S8 contract 3): ``--ran`` split as for ``--not-run``, written with the plan's
spelling, once each, in the plan's order, ``left`` in the plan's order; the row in both
languages with and without ``left``; the plan's version up one minor step with ``status``
kept and its change-log rows; the statuses raised only when ``left`` is empty, with the device
test's change-log rows; the report's ``mode``, ``ran``, ``left``, ``statuses``,
``requirements``, and no ``not_run``; the refusals (a patch tag, no Accepted row, nothing still
unrun, ``none``, an ID not still unrun, notes in one language, a requirements refusal), each
writing nothing.

Planted bugs of step S8 contract 10 caught here:

- (7) ``--ran`` accepting an ID that is not unrun: ``RanTests.test_ran_must_be_still_unrun``.
- (8) a device test raising the statuses while one is left: ``RanTests.test_statuses_stay_
  while_one_is_left``.
- (21) the plan written before a refusal of the requirements: ``RanTests.test_requirements_
  refusal_writes_no_row``.
- (3), its reading side for the device test: ``RanTests.test_second_device_test_reads_the_
  earlier_row`` (the earlier ``Device test of`` row removes v0.2-S17 from the list).
- Found by planting, added after it: a patch tag accepted when the plan has an Accepted row
  for it (the case "patch tag" is refused for the missing row too):
  ``RanTests.test_patch_tag_is_refused_with_its_accepted_row``.

On ``origin/main`` (``098d959``) every test fails: ``accept-version`` there knows none of
``--device-test``, ``--ran``, and ``--notes-zh-file`` and exits 2.

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p test_accept_device_test.py -v
"""

import unittest

from flow_helpers import REQUIREMENTS, REQUIREMENTS_ZH, FlowCase
from not_run_helpers import (
    ACCEPTED_DAY, DAY, EN2, NOT_RUN2, TAG2, WATCHED, ZH2, accept_runs, accepted2_pair,
    plan2_pair, raised_requirements, requirements_zh, s8_files, texts,
)

FIRST = [(ACCEPTED_DAY, NOT_RUN2, "Fine.")]
SECOND = FIRST + [("2026-11-30", f"Device test of {TAG2}: ran v0.2-S17; not run: v0.2-S18, "
                                 "v0.2-S19", "None")]
BASE = s8_files(plan=accepted2_pair(FIRST))
BASE2 = s8_files(plan=accepted2_pair(SECOND))
PATCH_DAY = "2026-11-30"
# v0.2.0 accepted with v0.2-S17 not run, then the patch v0.2.1 accepted (version 2.0), so the
# patch tag has an Accepted row of its own and v0.2-S17 is still unrun (contract 4).
PATCHED = s8_files(plan=plan2_pair(
    [(ACCEPTED_DAY, f"Accepted as {TAG2}; not run: v0.2-S17", "Fine."),
     (PATCH_DAY, "Accepted as v0.2.1", "None")],
    "2.0", f"Accepted by Troy on {PATCH_DAY}", PATCH_DAY,
    [("1.0", ACCEPTED_DAY, f"Accepted by Troy as {TAG2}."),
     ("2.0", PATCH_DAY, "Accepted by Troy as v0.2.1.")],
    [("1.0", ACCEPTED_DAY, f"Troy 验收为 {TAG2}。"), ("2.0", PATCH_DAY, "Troy 验收为 v0.2.1。")],
    zh=[(ACCEPTED_DAY, "已验收为 v0.2.0；没有运行：v0.2-S17", "很好。"),
        (PATCH_DAY, "已验收为 v0.2.1", "无")]))
CHANGE_EN = "Device test of v0.2.0 by Troy: F03, F05, F06 usable on Troy's devices."
CHANGE_ZH = "Troy 完成了 v0.2.0 的设备测试：F03、F05、F06 在 Troy 的设备上可用。"


def device_test(ran: str, tag: str = TAG2) -> list:
    """The options of a device test on ``DAY``, without the notes options."""
    return ["--tag", tag, "--device-test", "--ran", ran, "--date", DAY]


# Accepted cases: base, --ran value, the English Result written, the ran IDs, and left.
WRITTEN = {
    "one": (BASE, "v0.2-S17",
            f"Device test of {TAG2}: ran v0.2-S17; not run: v0.2-S18, v0.2-S19",
            ["v0.2-S17"], ["v0.2-S18", "v0.2-S19"]),
    "two, given out of order": (BASE, "v0.2-S19,v0.2-s17",
                                f"Device test of {TAG2}: ran v0.2-S17, v0.2-S19; not run: v0.2-S18",
                                ["v0.2-S17", "v0.2-S19"], ["v0.2-S18"]),
    "all": (BASE, "v0.2-s19, v0.2-S17,,v0.2-S18 ,v0.2-S17",
            f"Device test of {TAG2}: ran v0.2-S17, v0.2-S18, v0.2-S19",
            ["v0.2-S17", "v0.2-S18", "v0.2-S19"], []),
    "second, one": (BASE2, "v0.2-S19", f"Device test of {TAG2}: ran v0.2-S19; not run: v0.2-S18",
                    ["v0.2-S19"], ["v0.2-S18"]),
    "second, rest": (BASE2, "v0.2-S18,v0.2-S19", f"Device test of {TAG2}: ran v0.2-S18, v0.2-S19",
                     ["v0.2-S18", "v0.2-S19"], []),
}
ZH_RESULT = {
    "one": "v0.2.0 的设备测试：运行了 v0.2-S17；没有运行：v0.2-S18、v0.2-S19",
    "two, given out of order": "v0.2.0 的设备测试：运行了 v0.2-S17、v0.2-S19；没有运行：v0.2-S18",
    "all": "v0.2.0 的设备测试：运行了 v0.2-S17、v0.2-S18、v0.2-S19",
    "second, one": "v0.2.0 的设备测试：运行了 v0.2-S19；没有运行：v0.2-S18",
    "second, rest": "v0.2.0 的设备测试：运行了 v0.2-S18、v0.2-S19",
}
# Refused cases: keyword arguments of accept_run, and the text a problem names (or None).
REFUSED = {
    "ran already": ({"base": BASE2, "args": device_test("v0.2-S17")}, "v0.2-S17"),
    "ran at the acceptance": ({"base": BASE, "args": device_test("v0.2-S16")}, "v0.2-S16"),
    "Claude's scenario": ({"base": BASE, "args": device_test("v0.2-S01")}, "v0.2-S01"),
    "one of two ran already": ({"base": BASE2, "args": device_test("v0.2-S18,v0.2-S17")},
                               "v0.2-S17"),
    "none": ({"base": BASE, "args": device_test("none")}, None),
    "no part": ({"base": BASE, "args": device_test(",")}, None),
    "patch tag": ({"base": BASE, "args": device_test("v0.2-S17", "v0.2.1")}, None),
    "no Accepted row": ({"base": s8_files(), "args": device_test("v0.2-S17")}, None),
    "nothing unrun": ({"base": s8_files(plan=accepted2_pair([(ACCEPTED_DAY, f"Accepted as {TAG2}",
                                                              "Fine.")])),
                       "args": device_test("v0.2-S17")}, None),
    "notes in one language": ({"base": BASE, "args": device_test("v0.2-S17"), "zh": ""}, None),
    "requirements refusal": ({"base": BASE, "args": device_test("v0.2-S17,v0.2-S18,v0.2-S19"),
                              "files": {REQUIREMENTS_ZH: requirements_zh(drop=("F05",))}}, None),
    "patch tag with its Accepted row": ({"base": PATCHED,
                                         "args": device_test("v0.2-S17", "v0.2.1")}, None),
}


class RanTests(FlowCase):
    """Step S8 contract 3: the row, the header, the statuses, the report, and the refusals."""

    @classmethod
    def setUpClass(cls):
        """Runs every case side by side, each in its own clone."""
        cases = {name: {"base": base, "args": device_test(value)}
                 for name, (base, value, _, _, _) in WRITTEN.items()}
        cases.update({name: kwargs for name, (kwargs, _) in REFUSED.items()})
        cases["requirements refusal, one left"] = {
            "base": BASE, "args": device_test("v0.2-S17"),
            "files": {REQUIREMENTS_ZH: requirements_zh(drop=("F05",))}}
        cases["first tag after its patch"] = {"base": PATCHED, "args": device_test("v0.2-S17")}
        cls.runs = accept_runs(cases)

    def found(self, name: str) -> dict:
        """A case's files as text after a run that must exit 0."""
        self.report_of(self.runs[name].out, 0, "accept-version")
        return texts(self.runs[name])

    def expected_plan(self, name: str) -> dict:
        """The plan pair the case must leave: its base record plus the new row on ``DAY``, a
        minor step up, the status kept, and the device test's change-log rows."""
        base, _, result, _, _ = WRITTEN[name]
        rows = SECOND if base is BASE2 else FIRST
        return accepted2_pair(rows + [(DAY, result, "Fine.")])

    def assert_refused(self, name: str, text=None) -> None:
        """Exit 1, ``ok`` false, a problem (naming the text), and all four files unchanged."""
        run = self.runs[name]
        report = self.report_of(run.out, 1, "accept-version")
        self.assertNotEqual(report["problems"], [], run.out.describe())
        if text is not None:
            self.assertTrue(any(text.lower() in str(p).lower() for p in report["problems"]),
                            report["problems"])
        for rel in WATCHED:
            self.assertEqual(run.after[rel], run.before[rel], rel)

    def test_row_and_header_in_both_languages(self):
        """Each accepted case: the plan and its mirror are the base with the new row (``Device
        test of v0.2.0: ran ...[; not run: ...]``, ``v0.2.0 的设备测试：运行了 ...[；没有运行：...]``),
        the version a minor step up (1.0 to 1.1, 1.1 to 1.2), ``updated`` the date, the status
        unchanged, and the change-log rows ``Device test of v0.2.0 by Troy.`` and ``Troy 完成了
        v0.2.0 的设备测试。``."""
        for name in WRITTEN:
            with self.subTest(case=name):
                found = self.found(name)
                expected = self.expected_plan(name)
                self.assertEqual(found[EN2], expected[EN2])
                self.assertEqual(found[ZH2], expected[ZH2])
                self.assertIn(f"| {DAY} | {ZH_RESULT[name]} | 很好。 |\n", found[ZH2])

    def test_statuses_stay_while_one_is_left(self):
        """Planted bug 8: a device test that leaves a scenario unrun changes neither
        requirements file."""
        for name, (_, _, _, _, left) in WRITTEN.items():
            if not left:
                continue
            with self.subTest(case=name):
                run = self.runs[name]
                self.report_of(run.out, 0, "accept-version")
                for rel in (REQUIREMENTS, REQUIREMENTS_ZH):
                    self.assertEqual(run.after[rel], run.before[rel], rel)

    def test_statuses_rise_once_none_is_left(self):
        """The last scenarios ran (in one device test or after an earlier one): F03, F05, and
        F06 become ``Usable on Troy's devices``, the requirements 1.4, with the rows ``Device
        test of v0.2.0 by Troy: F03, F05, F06 usable on Troy's devices.`` and its Chinese."""
        expected = raised_requirements(CHANGE_EN, CHANGE_ZH)
        for name in ("all", "second, rest"):
            with self.subTest(case=name):
                found = self.found(name)
                self.assertEqual(found[REQUIREMENTS], expected[REQUIREMENTS])
                self.assertEqual(found[REQUIREMENTS_ZH], expected[REQUIREMENTS_ZH])

    def test_report(self):
        """``mode`` device-test, ``ran`` and ``left`` in the plan's order, ``statuses``,
        ``requirements``, ``changed``, today's keys, and no ``not_run``."""
        for name, (base, _, _, ran, left) in WRITTEN.items():
            with self.subTest(case=name):
                report = self.report_of(self.runs[name].out, 0, "accept-version")
                raised = not left
                old = "1.1" if base is BASE2 else "1.0"
                new = "1.2" if base is BASE2 else "1.1"
                self.assertEqual((report.get("mode"), report.get("ran"), report.get("left")),
                                 ("device-test", ran, left))
                self.assertEqual(report.get("statuses"),
                                 ["F03", "F05", "F06"] if raised else [])
                self.assertIn("requirements", report)
                self.assertEqual(report["requirements"],
                                 {"from": "1.3", "to": "1.4"} if raised else None)
                self.assertEqual(report.get("changed"),
                                 [EN2, ZH2] + ([REQUIREMENTS, REQUIREMENTS_ZH] if raised else []))
                self.assertEqual((report.get("tag"), report.get("plan"), report.get("mirror"),
                                  report.get("version"), report.get("updated")),
                                 (TAG2, EN2, ZH2, {"from": old, "to": new}, DAY))
                self.assertNotIn("not_run", report)

    def test_second_device_test_reads_the_earlier_row(self):
        """After ``Device test of v0.2.0: ran v0.2-S17; ...``, the list still unrun is v0.2-S18
        and v0.2-S19: ``--ran v0.2-S19`` leaves v0.2-S18 only."""
        report = self.report_of(self.runs["second, one"].out, 0, "accept-version")
        self.assertEqual(report.get("left"), ["v0.2-S18"])

    def test_ran_must_be_still_unrun(self):
        """Planted bug 7: v0.2-S17 after a device test ran it, v0.2-S16 that ran at the
        acceptance, and Claude's v0.2-S01: exit 1, a problem names the ID, nothing written."""
        for name in ("ran already", "ran at the acceptance", "Claude's scenario",
                     "one of two ran already"):
            with self.subTest(case=name):
                self.assert_refused(name, REFUSED[name][1])

    def test_refusals_write_nothing(self):
        """``none``, ``,``, a patch tag, a plan without an Accepted row for the tag, a version
        with nothing still unrun, and notes in one language: exit 1, nothing written."""
        for name in ("none", "no part", "patch tag", "no Accepted row", "nothing unrun",
                     "notes in one language"):
            with self.subTest(case=name):
                self.assert_refused(name)

    def test_requirements_refusal_writes_no_row(self):
        """Planted bug 21: the last scenarios ran but the mirror's features table lacks F05:
        exit 1 and no file written, the plan included; with one left, the same files are
        fine."""
        self.assert_refused("requirements refusal")
        self.report_of(self.runs["requirements refusal, one left"].out, 0, "accept-version")

    def test_patch_tag_is_refused_with_its_accepted_row(self):
        """Found by planting ("patch tag" above is also refused for its missing Accepted row):
        the plan holds ``Accepted as v0.2.0; not run: v0.2-S17`` and then ``Accepted as
        v0.2.1``, and ``--device-test --tag v0.2.1 --ran v0.2-S17`` exits 1 and writes nothing,
        only because v0.2.1 is a patch tag; the same plan with ``--tag v0.2.0`` is accepted,
        with nothing left."""
        self.assert_refused("patch tag with its Accepted row")
        report = self.report_of(self.runs["first tag after its patch"].out, 0, "accept-version")
        self.assertEqual((report.get("ran"), report.get("left")), (["v0.2-S17"], []))


if __name__ == "__main__":
    unittest.main()
