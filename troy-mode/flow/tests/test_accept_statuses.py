"""accept-version sets the statuses only when every scenario ran (R29; step S8 contract 2.4 and
2.5).

Written from the step S8 contract, tstack issue #150, and the plan after v0.2 (section 4.8, its
second settlement: ``accept-version`` itself sets the statuses) before the code. The fixture's
requirements (``not_run_helpers``) list F01 and F02 in v0.1, F03, F05, and F06 in v0.2, and F04
in v0.3 between F03 and F05, in both languages, each with a change log and the header version
1.3. Each case runs in its own clone; the plan, its mirror, and both requirements files are kept
byte for byte before and after.

Covered:

- Step S8 contract 2.4: for a version's first tag with ``--not-run none``, each feature of that
  version gets ``Usable on Troy's devices`` (``在 Troy 的设备上可用``), every other byte stays (CRLF
  kept), the header version rises one minor step (1.3 to 1.4, 0.9 to 0.10), ``updated`` is the
  date, ``status`` stays, and each file gets its change-log row with the feature IDs in table
  order; a patch never changes the requirements, and the requirements need not even exist when
  they do not change; every refusal of the requirements and of the plan writes nothing.
- Step S8 contract 2.5: ``mode``, ``not_run`` [], ``statuses``, ``requirements``, and ``changed``
  in its order for an acceptance that raised the statuses.

Planted bugs of step S8 contract 10 caught here:

- (6) the requirements raised on a patch: ``StatusTests.test_patch_never_changes_the_
  requirements``.
- (20) a status set on a feature of another version: ``StatusTests.test_features_of_other_
  versions_keep_their_status`` and ``test_statuses_rise_for_the_versions_features``.
- (21) the requirements written before a refusal of the plan, or the plan written before a
  refusal of the requirements: ``RefusalTests.test_requirements_refusals_write_nothing`` and
  ``test_plan_refusals_write_no_requirements``.
- (1), with ``test_accept_not_run.py``: the statuses rise only with ``none``, here the positive
  side (``test_statuses_rise_for_the_versions_features``).

On ``origin/main`` (``098d959``) every test fails: ``accept-version`` there exits 2 on
``--notes-zh-file`` and ``--not-run``. Step S8 contract 11 names "a patch acceptance not
touching the requirements" as today's behavior, but its command line needs the new options, so
``test_patch_never_changes_the_requirements`` fails there too.

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p test_accept_statuses.py -v
"""

import unittest
from dataclasses import replace

from flow_helpers import REQUIREMENTS, REQUIREMENTS_ZH, FlowCase, crlf
from not_run_helpers import (
    ACCEPTED_DAY, DAY, EN2, FEATURES, TAG2, WATCHED, ZH2, accept_runs, accepted2_pair,
    plan2_text, raised_requirements, requirements_en, requirements_pair, requirements_zh,
    s8_files, texts,
)

CHANGE_EN = "Accepted by Troy as v0.2.0: F03, F05, F06 usable on Troy's devices."
CHANGE_ZH = "Troy 验收为 v0.2.0：F03、F05、F06 在 Troy 的设备上可用。"
MOVED = tuple(replace(f, version="v0.3") if f.version == "v0.2" else f for f in FEATURES)
PATCH_BASE = s8_files(plan=accepted2_pair([(ACCEPTED_DAY, f"Accepted as {TAG2}", "Fine.")]))
GONE = {REQUIREMENTS: None, REQUIREMENTS_ZH: None}


def acceptance(not_run: str = "none", tag: str = TAG2) -> list:
    """The options of an acceptance on ``DAY``, without the notes options."""
    return ["--tag", tag, "--not-run", not_run, "--date", DAY]


def accepted_plan() -> dict:
    """v0.2's plan pair after ``--not-run none`` on ``DAY``: today's acceptance."""
    return {EN2: plan2_text("en", "1.0", f"Accepted by Troy on {DAY}", DAY,
                            [(DAY, f"Accepted as {TAG2}", "Fine.")],
                            [("1.0", DAY, f"Accepted by Troy as {TAG2}.")]),
            ZH2: plan2_text("zh-CN", "1.0", f"Troy 已于 {DAY} 验收", DAY,
                            [(DAY, f"已验收为 {TAG2}", "很好。")],
                            [("1.0", DAY, f"Troy 验收为 {TAG2}。")])}


def without_plan_log(text: str) -> str:
    """The plan's mirror with its change-log table replaced by ``无。``."""
    heading = "## 6. 修改记录\n"
    return text.split(heading)[0] + heading + "\n无。\n"


# Refusals of the requirements (contract 2.4's list), each with --not-run none on v0.2.0.
REQUIREMENT_REFUSALS = {
    "English requirements missing": {REQUIREMENTS: None},
    "mirror missing": {REQUIREMENTS_ZH: None},
    "English without a header": {REQUIREMENTS: requirements_en(header=False)},
    "mirror without a header": {REQUIREMENTS_ZH: requirements_zh(header=False)},
    "versions differ": {REQUIREMENTS_ZH: requirements_zh(version="1.2")},
    "no Status column": {REQUIREMENTS: requirements_en(status_column=False)},
    "no 状态 column": {REQUIREMENTS_ZH: requirements_zh(status_column=False)},
    "mirror lacks F05": {REQUIREMENTS_ZH: requirements_zh(drop=("F05",))},
    "the version has no feature": {REQUIREMENTS: requirements_en(MOVED),
                                   REQUIREMENTS_ZH: requirements_zh(MOVED)},
    "English without a change log": {REQUIREMENTS: requirements_en(log=None)},
    "mirror without a change log": {REQUIREMENTS_ZH: requirements_zh(log=None)},
}
# Refusals of the plan with valid requirements that would change.
PLAN_REFUSALS = {
    "plan's mirror without a change log": {ZH2: without_plan_log(plan2_text("zh-CN"))},
    "plan without the acceptance heading": {EN2: plan2_text("en").replace(
        "## 5. Acceptance record", "## 5. Sign-off")},
    "plan missing": {EN2: None},
}


class StatusTests(FlowCase):
    """Step S8 contract 2.4 and 2.5: the statuses of a version accepted with every scenario."""

    @classmethod
    def setUpClass(cls):
        """Runs every case side by side, each in its own clone."""
        cls.runs = accept_runs({
            "none": {"args": acceptance()},
            "crlf": {"args": acceptance(), "files": {REQUIREMENTS: crlf(requirements_en())}},
            "0.9": {"args": acceptance(), "base": s8_files(requirements=requirements_pair("0.9"))},
            "patch": {"args": acceptance(tag="v0.2.1"), "base": PATCH_BASE},
            "patch, no requirements": {"args": acceptance(tag="v0.2.1"), "base": PATCH_BASE,
                                       "files": GONE},
            "ids, no requirements": {"args": acceptance("v0.2-S17"), "files": GONE},
        })

    def found(self, name: str) -> dict:
        """A case's files as text after a run that must exit 0."""
        self.report_of(self.runs[name].out, 0, "accept-version")
        return texts(self.runs[name])

    def test_statuses_rise_for_the_versions_features(self):
        """F03, F05, and F06 (v0.2) become ``Usable on Troy's devices`` in English and ``在 Troy
        的设备上可用`` in Chinese; the version 1.4, ``updated`` the date, the status kept, and the
        change-log rows name F03, F05, F06 in table order; every other byte as it was."""
        found = self.found("none")
        expected = raised_requirements(CHANGE_EN, CHANGE_ZH)
        for rel in (REQUIREMENTS, REQUIREMENTS_ZH):
            with self.subTest(file=rel):
                self.assertEqual(found[rel], expected[rel])

    def test_features_of_other_versions_keep_their_status(self):
        """Planted bug 20: the rows of F01, F02 (v0.1) and F04 (v0.3, ``Not started``) stay byte
        for byte in both languages."""
        run = self.runs["none"]
        self.report_of(run.out, 0, "accept-version")
        for rel in (REQUIREMENTS, REQUIREMENTS_ZH):
            before = run.before[rel].decode("utf-8").split("\n")
            after = run.after[rel].decode("utf-8").split("\n")
            for fid in ("F01", "F02", "F04"):
                with self.subTest(file=rel, feature=fid):
                    old = [line for line in before if line.startswith(f"| {fid} |")]
                    new = [line for line in after if line.startswith(f"| {fid} |")]
                    self.assertEqual(len(old), 1, before)
                    self.assertEqual(new, old)

    def test_plan_row_has_todays_form(self):
        """With ``none``, the plan and its mirror are exactly today's acceptance:
        ``Accepted as v0.2.0`` and ``已验收为 v0.2.0``, 1.0, the status, the change-log rows."""
        found = self.found("none")
        expected = accepted_plan()
        self.assertEqual((found[EN2], found[ZH2]), (expected[EN2], expected[ZH2]))

    def test_report_names_the_statuses(self):
        """``mode`` acceptance, ``not_run`` [], ``statuses`` the three IDs, ``requirements``
        1.3 to 1.4, and ``changed`` the plan, its mirror, then both requirements files."""
        report = self.report_of(self.runs["none"].out, 0, "accept-version")
        self.assertEqual((report.get("mode"), report.get("not_run"), report.get("statuses"),
                          report.get("requirements")),
                         ("acceptance", [], ["F03", "F05", "F06"], {"from": "1.3", "to": "1.4"}))
        self.assertEqual(report.get("changed"), [EN2, ZH2, REQUIREMENTS, REQUIREMENTS_ZH])

    def test_crlf_is_kept(self):
        """A CRLF English requirements file stays CRLF, its changed lines and new row included;
        the LF mirror stays LF."""
        run = self.runs["crlf"]
        self.report_of(run.out, 0, "accept-version")
        expected = raised_requirements(CHANGE_EN, CHANGE_ZH)
        self.assertEqual(run.after[REQUIREMENTS], crlf(expected[REQUIREMENTS]))
        self.assertEqual(run.after[REQUIREMENTS_ZH], expected[REQUIREMENTS_ZH].encode("utf-8"))

    def test_version_rises_one_minor_step(self):
        """0.9 becomes 0.10 (a minor step, not 1.0), in both files and in the report."""
        found = self.found("0.9")
        expected = raised_requirements(CHANGE_EN, CHANGE_ZH, version="0.10", old="0.9")
        self.assertEqual((found[REQUIREMENTS], found[REQUIREMENTS_ZH]),
                         (expected[REQUIREMENTS], expected[REQUIREMENTS_ZH]))
        self.assertEqual(self.runs["0.9"].out.report.get("requirements"),
                         {"from": "0.9", "to": "0.10"})

    def test_patch_never_changes_the_requirements(self):
        """Planted bug 6: v0.2.1 with ``none``: the row ``Accepted as v0.2.1`` is added, both
        requirements files stay byte for byte, ``statuses`` [], ``requirements`` null, and
        ``changed`` the plan and its mirror."""
        run = self.runs["patch"]
        found = self.found("patch")
        self.assertIn(f"| {DAY} | Accepted as v0.2.1 | Fine. |\n", found[EN2])
        self.assertIn(f"| {DAY} | 已验收为 v0.2.1 | 很好。 |\n", found[ZH2])
        for rel in (REQUIREMENTS, REQUIREMENTS_ZH):
            self.assertEqual(run.after[rel], run.before[rel], rel)
        report = run.out.report
        self.assertEqual((report.get("statuses"), report.get("requirements", "missing"),
                          report.get("changed")), ([], None, [EN2, ZH2]))

    def test_requirements_need_not_exist_when_they_stay(self):
        """Without either requirements file, a patch with ``none`` and a first tag with a
        scenario not run still exit 0 and write the plan."""
        for name in ("patch, no requirements", "ids, no requirements"):
            with self.subTest(case=name):
                run = self.runs[name]
                self.report_of(run.out, 0, "accept-version")
                self.assertNotEqual(run.after[EN2], run.before[EN2])
                self.assertNotEqual(run.after[ZH2], run.before[ZH2])


class RefusalTests(FlowCase):
    """Step S8 contract 2.4: a refusal writes nothing, neither the plan nor the requirements."""

    @classmethod
    def setUpClass(cls):
        """Runs every refusal and a control side by side, each in its own clone."""
        cases = {name: {"args": acceptance(), "files": files}
                 for name, files in {**REQUIREMENT_REFUSALS, **PLAN_REFUSALS}.items()}
        cases["control"] = {"args": acceptance()}
        cls.runs = accept_runs(cases)

    def assert_refused(self, name: str) -> None:
        """Exit 1, ``ok`` false, a problem, and all four files byte for byte as before."""
        run = self.runs[name]
        report = self.report_of(run.out, 1, "accept-version")
        self.assertNotEqual(report["problems"], [], run.out.describe())
        for rel in WATCHED:
            self.assertEqual(run.after[rel], run.before[rel], rel)

    def test_control_is_accepted(self):
        """The fixture as it is, with ``none``: exit 0."""
        self.report_of(self.runs["control"].out, 0, "accept-version")

    def test_requirements_refusals_write_nothing(self):
        """Planted bug 21: each refusal of the requirements leaves the plan and its mirror
        unchanged too."""
        self.test_control_is_accepted()
        for name in REQUIREMENT_REFUSALS:
            with self.subTest(case=name):
                self.assert_refused(name)

    def test_plan_refusals_write_no_requirements(self):
        """Planted bug 21: a plan the engine refuses leaves both requirements files unchanged,
        though ``none`` on a first tag would raise them."""
        self.test_control_is_accepted()
        for name in PLAN_REFUSALS:
            with self.subTest(case=name):
                self.assert_refused(name)


if __name__ == "__main__":
    unittest.main()
