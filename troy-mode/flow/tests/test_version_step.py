"""The release step ``version`` in ``status``, and ``brief`` with a ``[version]`` title (R28).

Written from the S7 contract (section 6, and section 3 for how the version files are read),
tstack issue #149, and the plan after v0.2 (sections 4.7 and 5.2's S7 row) before the code
exists. Black-box: ``troy_flow.py status --json`` (and once without ``--json``) and
``troy_flow.py brief`` run as subprocesses with a fake gh, on clones whose ``origin/main`` holds
the state each case needs. The releases are the ones ``test_release_status.py`` uses: v0.1.0 of
F01 and F02 released, tagged, and reviewed, then F03 of v0.2 accepted, so v0.2.0 is due; and
the patch v0.1.1 after B14's fix.

- ``StepTests``: ``next.step`` is ``version`` while a version file at origin/main does not hold
  the tag's version, with its keys (``title``, ``branch``, ``task`` null, ``merged_by`` f07,
  ``tag``, ``item``), before ``version-tests`` and before ``release-pr``, for a version's first
  tag and for a patch, and for each kind of version file.
- ``SkipTests``: the step is skipped when every version file holds the tag, so the steps of
  today follow.
- ``TextTests``: ``status``'s text line names ``raise-version --tag <tag>`` and the title.
- ``OpenPrTests``: an open ``[version]`` PR is continued first (``continue-pr``, ``task`` null,
  ``merged_by`` f07), before a stage PR and a release PR; with an open release PR the step never
  shows.
- ``AfterMergeTests``: a merged ``[version] Raise the version to <tag>`` commit (squashed too)
  makes that tag the release's target, so a patch goes on to ``release-pr``, or to ``version``
  again while a ``[version] files`` entry still holds the old version.
- ``BriefTests``: ``brief`` refuses every task with a ``[version]`` title.

Planted bugs of the S7 contract (section 10) caught here:

- "``v0.2.0`` compared with ``0.2.0`` (... the step does not skip)":
  ``SkipTests.test_skipped_when_pyproject_holds_the_tag`` and ``test_skipped_after_the_version_
  pr_merged``.
- "the step after the version tests": ``StepTests.test_version_comes_before_the_version_tests``.
- "a patch release without the step": ``AfterMergeTests.test_patch_needs_the_step_again_for_a_
  stale_entry``.
- "the Python version read outside ``[project]``": ``StepTests.test_version_in_another_table_
  does_not_count`` (and ``test_raise_version.py``).
- "the CMake version only read on one line": ``SkipTests.test_skipped_for_cpp_over_several_
  lines``.
- "``[version] files`` ignored by the checks": ``StepTests.test_a_stale_entry_needs_the_step``.
- "``brief`` allowing a task with a ``[version]`` title": ``BriefTests``.
- "``merged_by`` troy for the ``[version]`` PR": ``StepTests.test_step_when_pyproject_is_behind``
  and ``OpenPrTests.test_open_version_pr_is_continued``.
- "the version step shown while a release PR is open": ``OpenPrTests.test_no_version_step_while_
  a_release_pr_is_open``.
- "the target after a merged ``[version]`` commit not found for a patch":
  ``AfterMergeTests.test_patch_target_after_the_version_pr`` and ``test_squashed_version_
  commit_counts``.

On ``origin/main`` (fed3d27) the tests of the new behavior fail. These pass there by design,
since they pin that the step is skipped, or never shown, and that what follows is today's:
``SkipTests.test_first_release_holding_its_tag_gets_the_version_tests``,
``test_skipped_when_pyproject_holds_the_tag``, ``test_skipped_after_the_version_pr_merged``,
``test_release_pr_after_the_version_pr_and_the_tests``, ``test_skipped_for_cpp_on_one_line``,
``test_skipped_for_cpp_over_several_lines``, ``AfterMergeTests.test_merged_patch_release_is_no_
longer_the_target``, ``OpenPrTests.test_no_version_step_while_a_release_pr_is_open``, and the
control ``BriefTests.test_controls_get_a_brief``.

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_version_step.py" -v
"""

import unittest
from dataclasses import replace
from typing import Mapping, Optional

from flow_helpers import (
    ANY, CONFIG, F01, F02, F03, Fakes, FlowCase, Outcome, Project, accepted_plan_files,
    base_files, base_step, bug_step, comments, config_text, merged_pr, origin_repo, parallel,
    plugin_checks_files, pr, release_pr, release_step, release_title, run_engine, stage_pr,
    stages, step, tests_title, version_tests_step,
)
from version_file_helpers import (
    INIT_ENTRY, INIT_PATH, cmake_multi_line, cmake_one_line, init_text, pyproject,
    version_branch, version_step, version_table, version_title,
)

F03V2 = replace(F03, version="v0.2")
THREE = (F01, F02, F03V2)
CURRENT = plugin_checks_files()
TAG = "v0.1.0"
PATCH = "v0.1.1"
NEXT = "v0.2.0"
RETRO = "Retrospective: v0.1.0\n\nNothing repeated in two or more PRs."
ACCEPTED_PLAN = accepted_plan_files("v0.1", ["F01", "F02"], [TAG])
PATCH_PLAN = accepted_plan_files("v0.1", ["F01", "F02"], [TAG, PATCH])
DONE = {"releases": [TAG], "merged": [merged_pr(40, release_title(TAG))],
        "comments": {40: comments(RETRO)}}
CRASH = "Crash on empty history"
TOOL_FIRST = ('[tool.bumpver]\nversion = "0.2.0"\n\n'
              '[project]\nname = "wordcount"\nversion = "0.1.0"\n')
ENTRY_TOML = version_table([INIT_ENTRY])


def files_of(lang: str = "python", extra: Optional[Mapping] = None,
             config_extra: str = "") -> dict:
    """Base files of the three features with the plugin's troy-check copy.

    Args:
        lang: The pack, ``python`` or ``cpp``.
        extra: More files, which replace the defaults of the same path.
        config_extra: Raw TOML appended to the config, such as a ``[version]`` table.

    Returns:
        Paths mapped to content.
    """
    return base_files(THREE, lang=lang, config_extra=config_extra,
                      extra={**CURRENT, **dict(extra or {})})


def released(files: Optional[Mapping] = None) -> list:
    """v0.1.0 released: F01 and F02 accepted, v0.1's tests, and the release commit."""
    return [base_step(dict(files) if files is not None else files_of()), *stages(F01, 6),
            *stages(F02, 6), version_tests_step("v0.1"), release_step(TAG, ACCEPTED_PLAN)]


def v2_ready(files: Optional[Mapping] = None) -> list:
    """v0.1.0 released and F03 of v0.2 accepted: v0.2.0's release is due."""
    return released(files) + stages(F03V2, 6)


def patched(files: Optional[Mapping] = None) -> list:
    """v0.1.0 released and B14's PR A and PR B merged since: a patch v0.1.1 may follow."""
    return released(files) + [bug_step("B14", "test", "Bug B14"),
                              bug_step("B14", "fix", "Bug B14")]


PY_HELD = files_of(extra={"pyproject.toml": pyproject("0.2.0")})
WITH_INIT = files_of(extra={INIT_PATH: init_text("0.1.0")})
RAISE_NEXT = version_step(NEXT, {"pyproject.toml": pyproject("0.2.0")})
RAISE_PATCH = version_step(PATCH, {"pyproject.toml": pyproject("0.1.1")})
ADD_ENTRY = step("[rules] Add the package version to [version] files",
                 {CONFIG: config_text("python", ENTRY_TOML)})
VERSION_PR = pr(70, version_title(NEXT), version_branch(NEXT))

# Each case: (steps, fakes keyword arguments) or (steps, fakes keyword arguments, "text").
CASES = {
    "v0.2 behind": (v2_ready(), DONE),
    "v0.2 behind, text": (v2_ready(), DONE, "text"),
    "v0.2 behind, tests merged": (v2_ready() + [version_tests_step("v0.2")], DONE),
    "v0.2 held": (v2_ready(PY_HELD), DONE),
    "v0.2 raised": (v2_ready() + [RAISE_NEXT], DONE),
    "v0.2 raised, tests merged": (v2_ready() + [RAISE_NEXT, version_tests_step("v0.2")], DONE),
    "tool table first": (v2_ready(files_of(extra={"pyproject.toml": TOOL_FIRST})), DONE),
    "cpp one line held": (v2_ready(files_of("cpp", {"CMakeLists.txt": cmake_one_line("0.2.0")})),
                          DONE),
    "cpp multi-line held": (
        v2_ready(files_of("cpp", {"CMakeLists.txt": cmake_multi_line("0.2.0")})), DONE),
    "cpp behind": (v2_ready(files_of("cpp", {"CMakeLists.txt": cmake_multi_line("0.1.0")})), DONE),
    "cpp without VERSION": (v2_ready(files_of("cpp", {"CMakeLists.txt": cmake_one_line(None)})),
                            DONE),
    "entries held": (v2_ready(files_of(extra={"pyproject.toml": pyproject("0.2.0"),
                                              INIT_PATH: init_text("0.2.0")},
                                       config_extra=ENTRY_TOML)), DONE),
    "entry behind": (v2_ready(files_of(extra={"pyproject.toml": pyproject("0.2.0"),
                                              INIT_PATH: init_text("0.1.0")},
                                       config_extra=ENTRY_TOML)), DONE),
    "first release held": ([base_step(files_of()), *stages(F01, 6), *stages(F02, 6)], {}),
    "first release behind": ([base_step(files_of(extra={"pyproject.toml": pyproject("0.0.1")})),
                              *stages(F01, 6), *stages(F02, 6)], {}),
    "open release PR": (v2_ready(), {**DONE, "prs": [release_pr(50, NEXT)]}),
    "open version PR": (v2_ready(), {**DONE, "prs": [VERSION_PR]}),
    "open version PR and release PR": (v2_ready(),
                                       {**DONE, "prs": [release_pr(50, NEXT), VERSION_PR]}),
    "open version PR and stage PR": (released() + stages(F03V2, 3),
                                     {**DONE, "prs": [stage_pr(35, F03V2, 4), VERSION_PR]}),
    "patch raised": (patched(WITH_INIT) + [RAISE_PATCH], DONE),
    "patch raised, squashed": (
        patched(WITH_INIT) + [version_step(PATCH, {"pyproject.toml": pyproject("0.1.1")},
                                           pr=12)], DONE),
    "patch, entry behind": (patched(WITH_INIT) + [RAISE_PATCH, ADD_ENTRY], DONE),
    "patch released": (patched(WITH_INIT) + [RAISE_PATCH, release_step(PATCH, PATCH_PLAN)], DONE),
    "patch tagged": (patched(WITH_INIT) + [RAISE_PATCH, release_step(PATCH, PATCH_PLAN)],
                     {**DONE, "releases": [TAG, PATCH],
                      "merged": [merged_pr(40, release_title(TAG)),
                                 merged_pr(61, release_title(PATCH))]}),
}
_RUNS: dict = {}


def run_case(case: tuple) -> Outcome:
    """Clones one origin and runs ``status --json``, or ``status`` for a text case."""
    steps, fakes = case[0], case[1]
    project = Project(steps)
    if len(case) > 2 and case[2] == "text":
        return run_engine(["status", "--repo", project.root], project.tmp, Fakes(**fakes))
    return project.status(fakes=Fakes(**fakes))


def runs() -> dict:
    """Runs every case once for the whole file, side by side."""
    if not _RUNS:
        for steps in {repr(case[0]): case[0] for case in CASES.values()}.values():
            origin_repo(steps)
        names = list(CASES)
        _RUNS.update(zip(names, parallel(run_case, [CASES[name] for name in names])))
    return _RUNS


def version_next(tag: str, item: str) -> dict:
    """The ``next`` keys of the step ``version`` for a tag (contract section 6)."""
    return dict(action="release", step="version", item=item, tag=tag, task=None,
                title=version_title(tag), branch=version_branch(tag), merged_by="f07")


V2_VERSION = version_next(NEXT, "v0.2")
V2_TESTS = dict(action="release", step="version-tests", item="v0.2", tag=NEXT, task="TE5",
                title=tests_title("v0.2"), branch="troy-mode/v0.2-tests", merged_by="f07")
V2_RELEASE_PR = dict(action="release", step="release-pr", item="v0.2", tag=NEXT, task="PM4",
                     title=release_title(NEXT), branch=f"troy-mode/release-{NEXT}",
                     merged_by="f07")


class StatusCase(FlowCase):
    """Reads the shared status runs."""

    @classmethod
    def setUpClass(cls):
        """Runs every case once."""
        cls.runs = runs()

    def report(self, name: str) -> dict:
        """The report of one case, which must have exit code 0."""
        return self.report_of(self.runs[name], 0, "status")


class StepTests(StatusCase):
    """Contract 6: the step ``version`` and its keys."""

    def test_step_when_pyproject_is_behind(self):
        """v0.2.0 due and ``pyproject.toml`` at origin/main holds 0.1.0: the step ``version``,
        with the ``[version]`` PR's title and branch, no role (``task`` null), merged by f07.

        Planted bug caught: "``merged_by`` troy for the ``[version]`` PR".
        """
        self.assert_next(self.report("v0.2 behind"), **V2_VERSION)

    def test_version_comes_before_the_version_tests(self):
        """v0.2's plan has scenarios Claude runs and no ``[v0.2 tests]`` commit: ``version``
        still comes first, not ``version-tests``.

        Planted bug caught: "the step after the version tests".
        """
        report = self.report("v0.2 behind")
        self.assertEqual(report["release"]["tag"], NEXT)
        self.assertNotEqual(report["release"]["claude_scenarios"], [])
        self.assertIs(report["release"]["tests_merged"], False)
        self.assertEqual(report["next"]["step"], "version")

    def test_version_comes_before_the_release_pr(self):
        """v0.2's tests merged but ``pyproject.toml`` still holds 0.1.0: ``version``, not
        ``release-pr``."""
        report = self.report("v0.2 behind, tests merged")
        self.assertIs(report["release"]["tests_merged"], True)
        self.assert_next(report, **V2_VERSION)

    def test_first_release_behind_needs_the_step(self):
        """v0.1.0, the version's first tag, with ``pyproject.toml`` at 0.0.1: ``version`` for
        v0.1.0, item v0.1."""
        self.assert_next(self.report("first release behind"), **version_next(TAG, "v0.1"))

    def test_cpp_build_file_behind_needs_the_step(self):
        """C/C++: ``CMakeLists.txt``'s ``project()`` holds ``VERSION 0.1.0``: ``version``. The
        Python build file, which a C/C++ project does not use, plays no part."""
        self.assert_next(self.report("cpp behind"), **V2_VERSION)

    def test_cpp_without_a_version_needs_the_step(self):
        """C/C++: ``project(textstats LANGUAGES C CXX)`` holds no version, so the build file
        does not hold the tag's version: ``version``."""
        self.assert_next(self.report("cpp without VERSION"), **V2_VERSION)

    def test_a_stale_entry_needs_the_step(self):
        """``pyproject.toml`` holds 0.2.0, but the ``[version] files`` entry
        ``src/wordcount/__init__.py`` holds 0.1.0: ``version``.

        Planted bug caught: "``[version] files`` ignored by the checks".
        """
        self.assert_next(self.report("entry behind"), **V2_VERSION)

    def test_version_in_another_table_does_not_count(self):
        """``[tool.bumpver]``'s ``version = "0.2.0"`` comes first, ``[project]``'s holds 0.1.0:
        the build file's version is 0.1.0, so ``version``.

        Planted bug caught: "the Python version read outside ``[project]``".
        """
        self.assert_next(self.report("tool table first"), **V2_VERSION)


class SkipTests(StatusCase):
    """Contract 6: the step skipped when every version file holds the tag's version."""

    def test_first_release_holding_its_tag_gets_the_version_tests(self):
        """v0.1.0, and ``base_files``'s ``pyproject.toml`` holds 0.1.0: ``version-tests``, as
        before S7. Passes on origin/main by design."""
        self.assert_next(self.report("first release held"), action="release",
                         step="version-tests", item="v0.1", tag=TAG, task="TE5",
                         title=tests_title("v0.1"), branch="troy-mode/v0.1-tests",
                         merged_by="f07")

    def test_skipped_when_pyproject_holds_the_tag(self):
        """``pyproject.toml`` holds 0.2.0 for v0.2.0: ``version-tests``. Passes on origin/main
        by design.

        Planted bug caught: "``v0.2.0`` compared with ``0.2.0``".
        """
        self.assert_next(self.report("v0.2 held"), **V2_TESTS)

    def test_skipped_after_the_version_pr_merged(self):
        """``[version] Raise the version to v0.2.0`` merged: ``version-tests`` next. Passes on
        origin/main by design.

        Planted bug caught: "``v0.2.0`` compared with ``0.2.0``".
        """
        self.assert_next(self.report("v0.2 raised"), **V2_TESTS)

    def test_release_pr_after_the_version_pr_and_the_tests(self):
        """The ``[version]`` PR and v0.2's tests merged: ``release-pr``. Passes on origin/main
        by design."""
        self.assert_next(self.report("v0.2 raised, tests merged"), **V2_RELEASE_PR)

    def test_skipped_for_cpp_on_one_line(self):
        """C/C++: ``project(textstats VERSION 0.2.0 LANGUAGES C CXX)``: ``version-tests``,
        although ``pyproject.toml`` (no version file of a C/C++ project) holds 0.1.0. Passes on
        origin/main by design."""
        self.assert_next(self.report("cpp one line held"), **V2_TESTS)

    def test_skipped_for_cpp_over_several_lines(self):
        """C/C++: ``VERSION 0.2.0`` on the second line of a ``project(`` command over three
        lines: ``version-tests``. Passes on origin/main by design.

        Planted bug caught: "the CMake version only read on one line".
        """
        self.assert_next(self.report("cpp multi-line held"), **V2_TESTS)

    def test_skipped_when_every_entry_holds_the_tag(self):
        """``pyproject.toml`` and the ``[version] files`` entry both hold 0.2.0:
        ``version-tests``."""
        self.assert_next(self.report("entries held"), **V2_TESTS)


class TextTests(StatusCase):
    """Contract 6: the text of ``status`` without ``--json``."""

    def test_next_line_names_raise_version_and_the_title(self):
        """The ``next`` line names ``raise-version --tag v0.2.0`` and the ``[version]`` title."""
        out = self.runs["v0.2 behind, text"]
        self.assertEqual(out.code, 0, out.describe())
        lines = [line for line in out.stdout.splitlines() if line.startswith("next ")]
        self.assertEqual(len(lines), 1, out.describe())
        self.assertIn("raise-version --tag v0.2.0", lines[0])
        self.assertIn(version_title(NEXT), lines[0])


class OpenPrTests(StatusCase):
    """Contract 6: an open ``[version]`` PR, and the open release PR."""

    def continued(self, name: str) -> None:
        """Asserts that the case continues the ``[version]`` PR #70, with no role, by f07."""
        self.assert_next(self.report(name), action="continue-pr", pr=70,
                         title=version_title(NEXT), branch=version_branch(NEXT), task=None,
                         merged_by="f07", item=ANY)

    def test_open_version_pr_is_continued(self):
        """An open ``[version] Raise the version to v0.2.0`` #70: ``continue-pr`` for it,
        ``task`` null, ``merged_by`` f07.

        Planted bug caught: "``merged_by`` troy for the ``[version]`` PR".
        """
        self.continued("open version PR")

    def test_version_pr_comes_before_the_release_pr(self):
        """Release PR #50 and ``[version]`` PR #70 open: #70 goes on first."""
        self.continued("open version PR and release PR")

    def test_version_pr_comes_before_a_stage_pr(self):
        """F03's stage 4 PR #35 and ``[version]`` PR #70 open: #70 goes on first, as a side PR
        does."""
        self.continued("open version PR and stage PR")

    def test_no_version_step_while_a_release_pr_is_open(self):
        """Release PR #50 for v0.2.0 open while ``pyproject.toml`` holds 0.1.0: the release
        PR's own step (``security-review``), never ``version``. Passes on origin/main by
        design.

        Planted bug caught: "the version step shown while a release PR is open".
        """
        report = self.report("open release PR")
        self.assertEqual((report["next"]["action"], report["next"]["pr"], report["next"]["tag"]),
                         ("release", 50, NEXT))
        self.assertEqual(report["next"]["step"], "security-review")


class AfterMergeTests(StatusCase):
    """Contract 6: the release's target after a merged ``[version]`` commit."""

    def assert_patch_release_pr(self, name: str) -> None:
        """Asserts the patch v0.1.1's ``release-pr`` step, by PM4 (a patch has no version
        tests)."""
        report = self.report(name)
        self.assert_next(report, action="release", step="release-pr", item="v0.1", tag=PATCH,
                         task="PM4", title=release_title(PATCH),
                         branch=f"troy-mode/release-{PATCH}", merged_by="f07")
        self.assertEqual((report["release"]["tag"], report["release"]["patch"]), (PATCH, True))

    def test_patch_target_after_the_version_pr(self):
        """``[version] Raise the version to v0.1.1`` merged after B14's fix, no release PR
        open: ``release``, tag v0.1.1, ``release-pr``.

        Planted bug caught: "the target after a merged ``[version]`` commit not found for a
        patch".
        """
        self.assert_patch_release_pr("patch raised")

    def test_squashed_version_commit_counts(self):
        """``[version] Raise the version to v0.1.1 (#12)``, as a squash merge leaves it: the
        same target and step.

        Planted bug caught: "the target after a merged ``[version]`` commit not found for a
        patch".
        """
        self.assert_patch_release_pr("patch raised, squashed")

    def test_patch_needs_the_step_again_for_a_stale_entry(self):
        """After the ``[version]`` PR for v0.1.1, a ``[rules]`` PR added a ``[version] files``
        entry that holds 0.1.0: the step ``version`` again, for v0.1.1.

        Planted bug caught: "a patch release without the step".
        """
        self.assert_next(self.report("patch, entry behind"), **version_next(PATCH, "v0.1"))

    def test_merged_patch_release_is_no_longer_the_target(self):
        """``[docs] Release v0.1.1`` merged after its ``[version]`` commit: its tag is next, as
        before S7. Passes on origin/main by design."""
        report = self.report("patch released")
        self.assertEqual((report["next"]["action"], report["next"]["tag"]), ("tag", PATCH))

    def test_tagged_patch_is_not_released_again(self):
        """v0.1.1 released and tagged after its ``[version]`` commit: the merged ``[version]``
        commit is older than a release commit, so it names no release in progress and
        ``next`` is no release of v0.1.1. Added after the planted bug "the target taken from a
        ``[version]`` commit older than a release commit" survived."""
        report = self.report("patch tagged")
        self.assertNotEqual((report["next"]["action"], report["next"]["tag"]),
                            ("release", PATCH))
        self.assertNotEqual((report["release"] or {}).get("tag"), PATCH)


TITLE = version_title(NEXT)
BRIEF_STEPS = released() + stages(F03V2, 3) + [bug_step("B1", "test", CRASH)]
# (task, item, title): the controls without the [version] title, then the refusals with it.
# TM7 on v0.2 was added after the planted bug "brief taking a [version] title as a version's
# [docs] title" survived: TM7 is the one task a version's [docs] title allows.
CONTROLS = (("TE1", "F03", None), ("DV3", "B1", None), ("TE5", "v0.2", None),
            ("CR1", "v0.2", tests_title("v0.2")), ("TM2", "v0.2", tests_title("v0.2")),
            ("TM7", "v0.2", None))
REFUSALS = (("TE1", "F03", TITLE), ("CR1", "F01", TITLE), ("DV3", "B1", TITLE),
            ("TE5", "v0.2", TITLE), ("CR1", "v0.2", TITLE), ("TM2", "v0.2", TITLE),
            ("TM7", "v0.2", TITLE))


class BriefTests(FlowCase):
    """Contract 6: ``brief`` refuses every task with ``--title "[version] ..."``."""

    @classmethod
    def setUpClass(cls):
        """Runs every brief once on one clone (F03 at stage 4, B1's PR A merged), side by side."""
        project = Project(BRIEF_STEPS)

        def brief(case: tuple) -> Outcome:
            """Runs one brief."""
            task, item, title = case
            args = ["brief", "--task", task, "--item", item]
            return project.run(*args, *(["--title", title] if title else []))
        cases = CONTROLS + REFUSALS
        cls.outs = dict(zip(cases, parallel(brief, cases)))

    def test_controls_get_a_brief(self):
        """Without the ``[version]`` title, TE1 on F03, DV3 on B1, TE5 on v0.2, and CR1 and TM2
        on v0.2 with its tests title get their briefs, so a refusal below is the title's."""
        for case in CONTROLS:
            with self.subTest(case=case):
                self.report_of(self.outs[case], 0, "brief")

    def test_version_title_is_refused_for_any_item(self):
        """A feature (F03, F01), a bug (B1), or a version (v0.2) with the ``[version]`` title:
        ``ok`` false, exit 1, a problem, and no prompt.

        Planted bug caught: "``brief`` allowing a task with a ``[version]`` title".
        """
        for case in REFUSALS:
            with self.subTest(case=case):
                report = self.report_of(self.outs[case], 1, "brief")
                self.assertNotEqual(report["problems"], [])
                self.assertFalse(report.get("prompt"))


if __name__ == "__main__":
    unittest.main()
