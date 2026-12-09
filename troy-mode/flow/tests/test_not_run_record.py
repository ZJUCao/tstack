"""Reading the acceptance record: the scenarios a version left unrun (R29; step S8 contract 4
and 5.1).

Written from the step S8 contract, tstack issue #150, and the plan after v0.2 (section 4.8)
before the code. The engine's reading is seen through ``status``: each entry of ``versions``
gains ``not_run``, its plan's list on ``origin/main``. Each case is a project whose first commit
holds the requirements (F01 and F02 in v0.1, F03 in v0.2) and v0.1's plan (Troy runs v0.1-S02,
v0.1-S04, and v0.1-S05) with the acceptance rows given; v0.2's plan has Troy's v0.2-S02.

Covered:

- Step S8 contract 4: only the Result cells of the record's first table, in table order, in the
  English plan; ``Accepted as v0.1.0`` (any case for the words) sets [], ``...; not run: <IDs>``
  sets the IDs (each once, in order), ``Device test of v0.1.0: ran ...`` removes the ran IDs;
  patch rows, ``Not accepted``, and other text change nothing; the notes cell and the mirror are
  never read; ``accepted_tags`` is unchanged.
- Step S8 contract 5.1: ``versions[].not_run`` from ``origin/main``, [] without a plan, an
  acceptance, or anything unrun.

Planted bugs of step S8 contract 10 caught here:

- (3) old rows read in the new form: ``ReadingTests.test_old_rows_mean_every_scenario_ran``
  (``Accepted as v0.1.0`` read as every scenario of Troy's not run) and
  ``test_notes_and_mirror_are_never_read`` (``not run`` read from the notes cell).
- (7) and (8), their reading side: ``test_device_test_rows_remove_the_ran_ids``.

On ``origin/main`` (``098d959``) every test fails, since ``versions`` entries have no
``not_run`` there, but one: ``AcceptedTagsTests.test_new_form_still_gives_the_tag`` passes there
by design (step S8 contract 4 and 11: ``accepted_tags`` is unchanged, and today's reading
already takes ``v0.1.0`` from ``Accepted as v0.1.0; not run: v0.1-S04``).

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p test_not_run_record.py -v
"""

import unittest
from dataclasses import replace

from flow_helpers import (
    F01, F02, F03, FlowCase, Project, base_step, fake_status_runs, version_plan_files,
)
from issues_helpers import TAG, project_files
from not_run_helpers import NOT_RUN1, V1_EN, device_row, released, v01_plan

THREE = (F01, F02, replace(F03, version="v0.2"))
D1, D2, D3 = "2026-11-29", "2026-12-02", "2026-12-04"
SECOND_TABLE = ("\n| Date | Result | Troy's notes |\n| --- | --- | --- |\n"
                f"| {D2} | Accepted as v0.1.0; not run: v0.1-S02 | None |\n")


def files(rows=None, zh=None, v2_rows=None, plan2: bool = True, en_text=None) -> dict:
    """The first commit's files: requirements for THREE, v0.1's plan with the rows, v0.2's plan.

    Args:
        rows: v0.1's English acceptance rows, or None for an empty record.
        zh: v0.1's Chinese rows, or None for the translated rows.
        v2_rows: v0.2's English acceptance rows, or None for an empty record.
        plan2: Whether v0.2 has a plan at all.
        en_text: A function that changes v0.1's English plan text, or None.
    """
    extra = v01_plan(rows, zh)
    if en_text is not None:
        extra[V1_EN] = en_text(extra[V1_EN])
    found = project_files(THREE, extra=extra)
    found.update(version_plan_files("v0.2", ["F03"], acceptance=v2_rows))
    if not plan2:
        for rel in [r for r in found if r.startswith("docs/versions/v0.2/")]:
            found.pop(rel)
    return found


def with_second_table(text: str) -> str:
    """v0.1's English plan with a second table in section 5, after the first."""
    return text.replace("\n## 6. Change log", SECOND_TABLE + "\n## 6. Change log", 1)


# Each case: the first commit's files, and the expected not_run of v0.1 and of v0.2.
CASES = {
    "new form": (files([(D1, NOT_RUN1, "None")]), [["v0.1-S04", "v0.1-S05"], []]),
    "old form": (files([(D1, f"Accepted as {TAG}", "None")]), [[], []]),
    "words in lower case": (files([(D1, f"accepted as {TAG}; not run: v0.1-S04", "None")]),
                            [["v0.1-S04"], []]),
    "each once, in order": (files([(D1, f"Accepted as {TAG}; not run: v0.1-S05, v0.1-S04, "
                                        "v0.1-S05", "None")]), [["v0.1-S05", "v0.1-S04"], []]),
    "notes hold not run": (files([(D1, f"Accepted as {TAG}",
                                   "not run: v0.1-S02, v0.1-S04")]), [[], []]),
    "mirror holds not run": (files([(D1, f"Accepted as {TAG}", "None")],
                                   zh=[(D1, "已验收为 v0.1.0；没有运行：v0.1-S04", "无")]),
                             [[], []]),
    "second table": (files([(D1, f"Accepted as {TAG}", "None")], en_text=with_second_table),
                     [[], []]),
    "device test, one left": (files([(D1, NOT_RUN1, "None"),
                                     device_row(D2, ["v0.1-S04"], ["v0.1-S05"])]),
                              [["v0.1-S05"], []]),
    "device test, none left": (files([(D1, NOT_RUN1, "None"),
                                      device_row(D2, ["v0.1-S04"], ["v0.1-S05"]),
                                      device_row(D3, ["v0.1-S05"])]), [[], []]),
    "device test of both": (files([(D1, NOT_RUN1, "None"),
                                   device_row(D2, ["v0.1-S04", "v0.1-S05"])]), [[], []]),
    "patch rows change nothing": (files([(D1, f"Accepted as {TAG}", "None"),
                                         (D2, "Accepted as v0.1.1; not run: v0.1-S02", "None")]),
                                  [[], []]),
    "patch row keeps the list": (files([(D1, f"Accepted as {TAG}; not run: v0.1-S04", "None"),
                                        (D2, "Accepted as v0.1.1", "None")]),
                                 [["v0.1-S04"], []]),
    "not accepted, then accepted": (files([("2026-11-27", "Not accepted", "F02 is not it."),
                                           (D1, f"Accepted as {TAG}; not run: v0.1-S05",
                                            "None")]), [["v0.1-S05"], []]),
    "other text": (files([(D1, NOT_RUN1, "None"),
                          (D2, "Checked v0.1-S04 again on the phone", "None")]),
                   [["v0.1-S04", "v0.1-S05"], []]),
    "both versions": (files([(D1, NOT_RUN1, "None")],
                            v2_rows=[(D2, "Accepted as v0.2.0; not run: v0.2-S02", "None")]),
                      [["v0.1-S04", "v0.1-S05"], ["v0.2-S02"]]),
    "no acceptance": (files(), [[], []]),
    "v0.2 without a plan": (files([(D1, NOT_RUN1, "None")], plan2=False),
                            [["v0.1-S04", "v0.1-S05"], []]),
}


class ReadingTests(FlowCase):
    """Step S8 contract 4 through ``status``'s ``versions[].not_run`` (contract 5.1)."""

    @classmethod
    def setUpClass(cls):
        """Runs status on one clone per case, side by side, and one whose working tree differs
        from ``origin/main``."""
        cls.outs = fake_status_runs({name: ([base_step(found)], {})
                                     for name, (found, _) in CASES.items()})
        project = Project([base_step(files([(D1, f"Accepted as {TAG}", "None")]))])
        for rel, text in v01_plan([(D1, NOT_RUN1, "None")]).items():
            project.write(rel, text)
        cls.tree = project.status()

    def not_run(self, name: str) -> list:
        """Each ``versions`` entry's ``not_run`` of a case, in order."""
        report = self.report_of(self.outs[name][0], 0, "status")
        self.assertEqual([v["version"] for v in report["versions"]], ["v0.1", "v0.2"])
        return [v.get("not_run", "missing") for v in report["versions"]]

    def check(self, *names: str) -> None:
        """Each named case's lists are the expected ones."""
        for name in names:
            with self.subTest(case=name):
                self.assertEqual(self.not_run(name), CASES[name][1])

    def test_new_form_sets_the_ids(self):
        """``Accepted as v0.1.0; not run: v0.1-S04, v0.1-S05`` gives those IDs; the words in
        lower case too; each ID once, in the cell's order; two versions each their own."""
        self.check("new form", "words in lower case", "each once, in order", "both versions")

    def test_old_rows_mean_every_scenario_ran(self):
        """Planted bug 3: ``Accepted as v0.1.0`` is [], not every scenario of Troy's."""
        self.check("old form")

    def test_notes_and_mirror_are_never_read(self):
        """Planted bug 3: ``not run:`` in the notes cell, in the mirror, or in a second table
        of section 5 changes nothing."""
        self.check("notes hold not run", "mirror holds not run", "second table")

    def test_device_test_rows_remove_the_ran_ids(self):
        """``Device test of v0.1.0: ran v0.1-S04; not run: v0.1-S05`` leaves v0.1-S05; a second
        that ran v0.1-S05, or one that ran both, leaves []."""
        self.check("device test, one left", "device test, none left", "device test of both")

    def test_patch_and_other_rows_change_nothing(self):
        """A patch row, with or without ``; not run:``, ``Not accepted``, and other text change
        nothing; the rows count in table order."""
        self.check("patch rows change nothing", "patch row keeps the list",
                   "not accepted, then accepted", "other text")

    def test_empty_without_an_acceptance_or_a_plan(self):
        """No acceptance row, or no plan for v0.2: []."""
        self.check("no acceptance", "v0.2 without a plan")

    def test_read_from_origin_main(self):
        """The working tree's plan names v0.1-S04 and v0.1-S05; ``origin/main``'s accepted
        every scenario: [] (contract 5.1)."""
        report = self.report_of(self.tree, 0, "status")
        self.assertEqual([v.get("not_run", "missing") for v in report["versions"]], [[], []])


class AcceptedTagsTests(FlowCase):
    """Step S8 contract 4: ``accepted_tags`` is unchanged."""

    def test_new_form_still_gives_the_tag(self):
        """v0.1.0's release commit with ``Accepted as v0.1.0; not run: v0.1-S04, v0.1-S05``:
        the acceptance is recorded, so the next action is ``tag`` for v0.1.0, not
        ``record-acceptance``. Passes on ``origin/main`` by design."""
        outs = fake_status_runs({"released": (released([(D1, NOT_RUN1, "None")]), {})})
        report = self.report_of(outs["released"][0], 0, "status")
        self.assertEqual((report["next"]["action"], report["next"].get("tag")), ("tag", TAG))


if __name__ == "__main__":
    unittest.main()
