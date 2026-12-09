"""retro's ``acceptance`` and ``pending`` (R29; step S8 contract 7).

Written from the step S8 contract, tstack issue #150, and the plan after v0.2 (section 4.8)
before the code. One history with four versions, each released on ``origin/main``: v0.1
accepted with v0.1-S04 and v0.1-S05 not run; v0.2 accepted with every scenario; v0.3 accepted
with v0.3-S02 not run and a later device test that ran it; v0.4 accepted with v0.4-S02 not run.
A second history has v0.1.0 released with an empty acceptance record, a third without v0.1's
plan.

Covered (step S8 contract 7): ``acceptance`` is the retrospective tag's row on ``origin/main``
(``tag``, ``date``, ``not_run``, [] when every scenario ran), null when the plan or the row is
missing; ``pending`` lists every version of the requirements whose plan has scenarios still
unrun, in version order, [] when none.

Planted bugs of step S8 contract 10 caught here:

- (15) ``retro.pending`` listing a version with nothing unrun: ``RetroTests.test_pending_lists_
  the_versions_with_scenarios_unrun`` (v0.2, every scenario ran; v0.3, its device test ran the
  rest) and ``test_pending_is_empty_with_nothing_unrun``.
- (3), its retro side: ``test_acceptance_of_a_version_that_ran_everything`` (``Accepted as
  v0.2.0`` gives []).

On ``origin/main`` (``098d959``) every test fails: the retro report there has neither
``acceptance`` nor ``pending``.

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p test_not_run_retro.py -v
"""

import unittest
from dataclasses import replace

from flow_helpers import (
    F01, F02, F03, F04, Fakes, FlowCase, Project, base_step, merged_pr, parallel,
    release_step, subject_commits, version_plan_files,
)
from issues_helpers import project_files
from not_run_helpers import NOT_RUN1, device_row, v01_plan

FEATURES = (F01, F02, replace(F03, version="v0.2"), replace(F04, version="v0.3", hard=()),
            replace(F04, id="F05", name="Watch folders", version="v0.4", hard=()))
DATES = {"v0.1": "2026-11-09", "v0.2": "2026-11-16", "v0.3": "2026-11-23", "v0.4": "2026-11-30"}


def plan(version: str, rows) -> dict:
    """A version's plan pair (the default scenarios: Troy runs ``<version>-S02``)."""
    ids = [f.id for f in FEATURES if f.version == version]
    return version_plan_files(version, ids, acceptance=list(rows))


PLANS = {
    "v0.1": v01_plan([(DATES["v0.1"], NOT_RUN1, "None")]),
    "v0.2": plan("v0.2", [(DATES["v0.2"], "Accepted as v0.2.0", "None")]),
    "v0.3": plan("v0.3", [(DATES["v0.3"], "Accepted as v0.3.0; not run: v0.3-S02", "None"),
                          device_row("2026-11-25", ["v0.3-S02"], tag="v0.3.0")]),
    "v0.4": plan("v0.4", [(DATES["v0.4"], "Accepted as v0.4.0; not run: v0.4-S02", "None")]),
}


STEPS = [base_step(project_files(FEATURES, extra=v01_plan()))] + [
    release_step(f"{version}.0", PLANS[version],
                 tags=[f"{v}.0" for v in DATES if v <= version]) for version in DATES]
EMPTY = [base_step(project_files((F01, F02), extra=v01_plan())),
         release_step("v0.1.0", v01_plan())]
NO_PLAN = [base_step(project_files((F01, F02), plans=False)), release_step("v0.1.0")]


def retro_runs(steps, tags) -> dict:
    """One clone of the history, and ``retro --tag <tag>`` for each tag, side by side."""
    project = Project(steps)
    shas = subject_commits(project)
    merged = [merged_pr(20 + i, subject, sha) for i, (subject, sha) in enumerate(shas.items())
              if subject.startswith("[docs] Release ")]
    fakes = {tag: Fakes(merged=merged) for tag in tags}
    outs = parallel(lambda tag: project.run("retro", "--tag", tag, fakes=fakes[tag]), list(tags))
    return dict(zip(tags, outs))


class RetroTests(FlowCase):
    """Step S8 contract 7."""

    @classmethod
    def setUpClass(cls):
        """Runs retro on each history, side by side."""
        histories = [(STEPS, ["v0.1.0", "v0.2.0", "v0.4.0"]), (EMPTY, ["v0.1.0"]),
                     (NO_PLAN, ["v0.1.0"])]
        found = parallel(lambda item: retro_runs(*item), histories)
        cls.outs = {"four": found[0], "empty": found[1], "no plan": found[2]}

    def report(self, history: str, tag: str) -> dict:
        """The retro report of one tag of one history, which must exit 0."""
        return self.report_of(self.outs[history][tag], 0, "retro")

    def test_acceptance_names_the_scenarios_not_run(self):
        """``retro --tag v0.1.0``: ``{"tag": "v0.1.0", "date": "2026-11-09", "not_run":
        ["v0.1-S04", "v0.1-S05"]}``; v0.4.0 likewise with v0.4-S02."""
        self.assertEqual(self.report("four", "v0.1.0").get("acceptance", "missing"),
                         {"tag": "v0.1.0", "date": DATES["v0.1"],
                          "not_run": ["v0.1-S04", "v0.1-S05"]})
        self.assertEqual(self.report("four", "v0.4.0").get("acceptance", "missing"),
                         {"tag": "v0.4.0", "date": DATES["v0.4"], "not_run": ["v0.4-S02"]})

    def test_acceptance_of_a_version_that_ran_everything(self):
        """``retro --tag v0.2.0``: ``not_run`` []."""
        self.assertEqual(self.report("four", "v0.2.0").get("acceptance", "missing"),
                         {"tag": "v0.2.0", "date": DATES["v0.2"], "not_run": []})

    def test_acceptance_null_without_the_row_or_the_plan(self):
        """An empty acceptance record, or no plan: ``acceptance`` null."""
        for history in ("empty", "no plan"):
            with self.subTest(history=history):
                report = self.report(history, "v0.1.0")
                self.assertIn("acceptance", report)
                self.assertIsNone(report["acceptance"])

    def test_pending_lists_the_versions_with_scenarios_unrun(self):
        """Planted bug 15: ``pending`` is v0.1 and v0.4 with their lists, in version order;
        v0.2 (every scenario ran) and v0.3 (its device test ran the rest) are left out. The
        same whichever tag the retrospective is for."""
        expected = [{"version": "v0.1", "not_run": ["v0.1-S04", "v0.1-S05"]},
                    {"version": "v0.4", "not_run": ["v0.4-S02"]}]
        for tag in ("v0.1.0", "v0.2.0", "v0.4.0"):
            with self.subTest(tag=tag):
                self.assertEqual(self.report("four", tag).get("pending", "missing"), expected)

    def test_pending_is_empty_with_nothing_unrun(self):
        """Planted bug 15: no version with scenarios unrun: ``pending`` []."""
        for history in ("empty", "no plan"):
            with self.subTest(history=history):
                self.assertEqual(self.report(history, "v0.1.0").get("pending", "missing"), [])


if __name__ == "__main__":
    unittest.main()
