"""R26: role checks on a slow suite (tstack #147; F07 design 6.1; F03 design 8.3 and 9.4).

Written from the plan after v0.2 (section 4.2, and section 5.2's row S2), tstack issue
#147, F07 design 6.1's paragraph "Role checks on a slow suite", and F03 design 8.3 and
9.4, before the code exists. Black-box, as F07's brief tests are: ``troy_flow.py brief
... --json`` runs as a subprocess on clones made with ``flow_helpers``, and the tests read
its report and prompt.

Fixtures. Each bench is one checkout. Before each batch of briefs, the bench writes the
last full run's report, ``reports/junit.xml`` (and, for some states, the role's own
``reports/junit-pr.xml``), into the checkout; ``reports/`` is git-ignored there, and
``brief`` needs no clean tree. So the same checkout and the same fakes give the briefs
below, at, and above the limit, and a brief above it is compared with the same brief at
it. The benches:

- ``briefs``: ``stops_helpers.brief_steps`` (features at every stage, bugs B12 at step B
  and B13 at step A, version v0.1), for every feature, bug, and version task.
- ``rules``: ``rule_helpers.rules_step`` (P01 fixed by cleanup PRs), for DV5, TE6, and the
  reviews of a cleanup PR. Its ``docs/rules.md`` holds the P rows only, so the fixture
  does not depend on the template's R rows, which this step changes.
- ``changed`` and ``rules changed``: the same, with a commit on the PR's branch that adds,
  changes, and deletes test files and changes other files.
- ``cpp`` and ``cpp changed``: the C/C++ pack, F01 at stage 5 and B12 at step B.
- ``team``: a home checkout with the team worktree ``.troy-teams/f01`` (F20), made by
  hand as ``team start`` makes it.

What R26 changes, and the tests that check it:

- The time, the sum of the top-level ``<testsuite>`` times: ``TimeTests``.
- No report or no readable time: the full suite and a note: ``TimeTests`` and
  ``EveryCodeTaskTests.test_no_report_is_as_today_with_a_note``.
- Above 100 seconds, only the PR's tests, by ID and by the changed test files:
  ``PythonSplitTests``, ``EveryCodeTaskTests``, ``ChangedTestFileTests``,
  ``NoSelectionTests``, and ``CppTests``.
- ``main_checks``: ``PythonSplitTests``, ``EveryCodeTaskTests``, and ``TeamTests``.
- Tasks outside ``CODE_TASKS`` unchanged: ``NonCodeTaskTests``.
- A team's time from the main checkout: ``TeamTests``.
- R26's row in the rules template and its mirror: ``RulesTemplateTests``.
- The entry skill's "Local checks" and "Running a role": ``SkillTests``.

The main session's release test (``release_test_steps``) is out of the CLI's reach, so no
test here covers it.

Planted bugs of the plan's section 5.2, row S2, and the tests that catch them:

- ``>=`` for ``>``: ``TimeTests.test_exactly_100_seconds_is_as_today``,
  ``EveryCodeTaskTests.test_at_the_limit_nothing_changes``, and
  ``CppTests.test_at_the_limit_the_full_suite_stays``.
- The role's own report read as the time: ``TimeTests.test_the_roles_own_report_never_counts``.
- The role told to write ``reports/junit.xml``: ``PythonSplitTests.test_role_never_writes_the_
  full_report`` and ``EveryCodeTaskTests.test_prompt_never_names_the_full_report``.
- Coverage kept for the role: ``PythonSplitTests.test_role_runs_no_coverage``,
  ``CppTests.test_no_gcovr_and_troy_check_without_coverage``, and
  ``EveryCodeTaskTests.test_checks_split_above_the_limit``.
- ``main_checks`` missing a step: ``PythonSplitTests.test_main_checks_hold_every_full_step``
  and ``EveryCodeTaskTests.test_main_checks_are_the_full_checks``.
- A team reading its own worktree's report: ``TeamTests.test_team_reads_the_main_checkouts_
  report`` and ``test_team_report_alone_does_not_split``.

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p "test_slow_suite.py" -v
"""

import re
import shlex
import unittest
from pathlib import Path
from typing import Mapping, Optional, Sequence

from flow_helpers import (
    F01, PLUGIN_ROOT, Fakes, FlowCase, Outcome, Project, base_files, base_step, bug_step,
    new_dir, option_value, pack_words, parallel, run_engine, stages, troy_check_step,
    write_file,
)
from rule_helpers import rules_step
from stops_helpers import BUG_A, REFACTOR, RULE_TEST_FIX, TEST_FIX, brief_steps, task_field
from teams2_helpers import add_team
from test_brief import python_rests, split_prefix
from test_entry_skill import section, split_skill

JUNIT = "reports/junit.xml"
JUNIT_PR = "reports/junit-pr.xml"
REPORT_FILES = (JUNIT, JUNIT_PR)
TROY_CHECK = ".troy-mode/checks/troy_check.py"
D69 = ("A test that the test plan runs only on another platform is skipped here, and "
       "troy-check code reports it under R09 or R10; CI checks it, so name it in your report "
       "and do not count it as a failure.")
WHICH_ID = "the tests whose names start with {id} and those of the test files the PR changes"
WHICH_FILES = "the tests of the test files the PR changes"
NO_TEST = "no test: this PR has no ID and changes no test file yet"
MAIN_SENTENCE = "The main session runs the full suite, coverage, and troy-check code."
PY_FULL_TEST = ("coverage", "run", "-m", "pytest", "--junitxml=reports/junit.xml", "||", "true")
PY_COVERAGE = ("coverage", "xml", "-o", "reports/coverage.xml")
CPP_FULL_TEST = ("ctest", "--preset", "coverage", "--output-junit", "$PWD/reports/junit.xml",
                 "||", "true")
# Step S6 contract 8 (tstack #148, R27): a bug's PR A runs its tests with the model fix too,
# into reports/model-junit.xml; above the limit that run takes the PR's selection.
MODEL_JUNIT = "--junitxml=reports/model-junit.xml"
PY_MODEL_TEST = ("pytest", MODEL_JUNIT, "||", "true")
REPORT_KEYS = ("checks", "prompt", "notes", "main_checks")
SKILL = PLUGIN_ROOT / "skills/troy-mode/SKILL.md"
TEMPLATES = PLUGIN_ROOT / "troy-mode/templates"
RULE_EN = ("When the last full test run took more than 100 seconds, by the time in "
           "`reports/junit.xml`, the brief of a role that runs code checks names only the PR's "
           "tests: the tests whose names start with the PR's feature or bug ID, and the test "
           "files the PR changes. The brief says that the main session runs the full suite, "
           "coverage, and `troy-check code`. A role's command that runs past two minutes moves "
           "to the background, and the role reports without its result. When no full run's "
           "time exists, the brief names the full suite.")
RULE_ZH = ("上一次完整测试运行超过 100 秒时（以 `reports/junit.xml` 里记的时间为准），"
           "要跑代码检查的角色，brief 只给它这个 PR 的测试：名字以 PR 的功能编号或 bug "
           "编号开头的测试，以及 PR 改动的测试文件；brief 还说明完整测试、覆盖率和 "
           "`troy-check code` 由主会话来跑。角色的命令运行超过两分钟就会转到后台，"
           "角色拿不到结果就交了报告。还没有完整运行的时间时，brief 照常给出完整测试。")


# ------------------------------------------------------------------ reports

def suite_xml(name: str, time: Optional[str]) -> str:
    """One ``<testsuite>`` element with one passing test case.

    Args:
        name: The suite's ``name``.
        time: The ``time`` attribute's text, or None to leave the attribute out.

    Returns:
        The element's XML.
    """
    attr = "" if time is None else f' time="{time}"'
    return (f'<testsuite name="{name}" errors="0" failures="0" skipped="0" tests="1"{attr}>\n'
            '<testcase classname="tests.test_f01" name="test_f01_t01_counts" time="0.010"/>\n'
            "</testsuite>\n")


def pytest_junit(*times: Optional[str], outer: Optional[str] = None) -> str:
    """A report in pytest's shape: a ``<testsuites>`` root with one ``<testsuite>`` per time.

    Args:
        *times: Each suite's ``time`` text, or None for a suite without one.
        outer: A ``time`` attribute for the ``<testsuites>`` root itself, or None.

    Returns:
        The XML text.
    """
    attr = "" if outer is None else f' time="{outer}"'
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            f'<testsuites name="pytest tests"{attr}>\n'
            + "".join(suite_xml("pytest", time) for time in times) + "</testsuites>\n")


def ctest_junit(time: str) -> str:
    """A report in CTest's shape: one ``<testsuite>`` as the root.

    Args:
        time: The root's ``time`` text.

    Returns:
        The XML text.
    """
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<testsuite name="Linux-c++" tests="1" failures="0" disabled="0" skipped="0" '
            f'hostname="" time="{time}" timestamp="2026-11-29T09:00:00">\n'
            '<testcase name="F01Suite.F01_T01_Counts" classname="F01Suite" time="0.01" '
            'status="run"/>\n</testsuite>\n')


FAST = pytest_junit("12.5")
SLOW = pytest_junit("161.9")
SLOW_SECONDS = "161.9"
# Each state: the report files of the checkout, path mapped to text; the others are removed.
STATES = {
    "none": {},
    "fast": {JUNIT: FAST},
    "limit": {JUNIT: pytest_junit("100.000")},
    "two at the limit": {JUNIT: pytest_junit("50", "50")},
    "ctest at the limit": {JUNIT: ctest_junit("100")},
    "above": {JUNIT: pytest_junit("100.1")},
    "slow": {JUNIT: SLOW},
    "two suites": {JUNIT: pytest_junit("60", "60")},
    "ctest root": {JUNIT: ctest_junit(SLOW_SECONDS)},
    "outer time": {JUNIT: pytest_junit("40", "50", outer="300")},
    "not xml": {JUNIT: "This is not a JUnit report <testsuite time=\n"},
    "empty": {JUNIT: ""},
    "no time": {JUNIT: pytest_junit(None)},
    "bad time": {JUNIT: pytest_junit("soon")},
    "pr only": {JUNIT_PR: pytest_junit("500")},
    "pr and fast": {JUNIT: FAST, JUNIT_PR: pytest_junit("500")},
}
UNREADABLE = ("not xml", "empty", "no time", "bad time")
# A team's states: (checkout, path) mapped to text; "main" is the home checkout.
TEAM_STATES = {
    "full": {("main", JUNIT): FAST},
    "main slow": {("main", JUNIT): SLOW},
    "main slow, team fast": {("main", JUNIT): SLOW, ("team", JUNIT): FAST},
    "team slow": {("team", JUNIT): SLOW},
    "team slow, main fast": {("main", JUNIT): FAST, ("team", JUNIT): SLOW},
}


# ------------------------------------------------------------------- briefs

_SHARED: dict = {}
_BENCHES: dict = {}


def shared_fakes() -> Fakes:
    """The one set of fakes every brief of this file uses, so every check names one mamba."""
    if "fakes" not in _SHARED:
        _SHARED["fakes"] = Fakes(fail=True)
    return _SHARED["fakes"]


def neutral() -> Path:
    """A folder in no repository, the current folder of every run (``--repo`` is passed)."""
    if "neutral" not in _SHARED:
        _SHARED["neutral"] = new_dir("slowneutral")
    return _SHARED["neutral"]


def brief_out(repo: Path, task: str, item: Optional[str], title: Optional[str]) -> Outcome:
    """Runs ``brief --task <task> [--item <item>] [--title <title>] --repo <repo> --json``.

    Args:
        repo: The checkout.
        task: The task ID.
        item: The item ID, or None for none.
        title: The ``--title`` value, or None.

    Returns:
        The outcome.
    """
    args = ["brief", "--task", task]
    if item:
        args += ["--item", item]
    if title:
        args += ["--title", title]
    return run_engine([*args, "--repo", str(repo), "--json"], neutral(), shared_fakes())


class Bench:
    """One checkout whose report files each batch of briefs sets first.

    Attributes:
        repo: The folder passed to ``--repo``.
        cases: A label mapped to ``(task, item or None, title or None)``.
        homes: A checkout key mapped to its folder; a state's paths are relative to them.
        states: A state's name mapped to its files, ``path`` (in the one checkout) or
            ``(checkout key, path)`` mapped to text.
        outs: ``(state, label)`` mapped to the outcome.
    """

    def __init__(self, repo: Path, cases: Mapping[str, tuple],
                 homes: Optional[Mapping[str, Path]] = None,
                 states: Optional[Mapping[str, Mapping]] = None) -> None:
        """Keeps the checkout, its cases, and its states; runs nothing yet."""
        self.repo = Path(repo)
        self.cases = dict(cases)
        self.homes = dict(homes) if homes else {"": self.repo}
        self.states = dict(states) if states else STATES
        self.outs: dict = {}

    def place(self, state: str) -> None:
        """Removes every report file of every checkout, then writes the state's files."""
        for home in self.homes.values():
            for rel in REPORT_FILES:
                path = home / rel
                if path.exists():
                    path.unlink()
        for key, text in self.states[state].items():
            home, rel = key if isinstance(key, tuple) else ("", key)
            write_file(self.homes[home], rel, text)

    def run(self, states: Sequence[str], labels: Optional[Sequence[str]] = None) -> None:
        """Runs, state by state, every case not yet run in that state, side by side.

        Args:
            states: The states, in order.
            labels: The cases, or None for all of them.
        """
        shared_fakes()
        neutral()
        for state in states:
            todo = [label for label in (labels or self.cases) if (state, label) not in self.outs]
            if not todo:
                continue
            self.place(state)
            outs = parallel(lambda label: brief_out(self.repo, *self.cases[label]), todo)
            self.outs.update({(state, label): out for label, out in zip(todo, outs)})


# label: (bench, task, item, title, the ID part of the selection or None)
CODE_CASES = {
    "DV1 for F04's mock": ("briefs", "DV1", "F04", None, "f04_t"),
    "DV2 for F01": ("briefs", "DV2", "F01", None, "f01_t"),
    "DV3 for bug B12": ("briefs", "DV3", "B12", None, "b12_"),
    "DV4 for F01": ("briefs", "DV4", "F01", None, "f01_t"),
    "DV5 for P01": ("rules", "DV5", "P01", REFACTOR, None),
    "TE1 for F05": ("briefs", "TE1", "F05", None, "f05_t"),
    "TE2 for bug B13": ("briefs", "TE2", "B13", BUG_A, "b13_"),
    "TE3 in F01's test fix": ("briefs", "TE3", "F01", TEST_FIX, "f01_t"),
    "TE4 in F01's test fix": ("briefs", "TE4", "F01", TEST_FIX, "f01_t"),
    "TE5 for v0.1": ("briefs", "TE5", "v0.1", None, None),
    "TE6 for P01": ("rules", "TE6", "P01", RULE_TEST_FIX, None),
    "TM2 for F05": ("briefs", "TM2", "F05", None, "f05_t"),
    "TM2 for P01": ("rules", "TM2", "P01", RULE_TEST_FIX, None),
    "TM3 for F01": ("briefs", "TM3", "F01", None, "f01_t"),
    "TM4 for F01": ("briefs", "TM4", "F01", None, "f01_t"),
    "CR1 for F01": ("briefs", "CR1", "F01", None, "f01_t"),
    "CR1 for bug B12": ("briefs", "CR1", "B12", None, "b12_"),
    "CR1 for v0.1": ("briefs", "CR1", "v0.1", None, None),
    "CR1 for P01": ("rules", "CR1", "P01", REFACTOR, None),
}
# label: (bench, task, item, title); every task here is outside CODE_TASKS.
NON_CODE_CASES = {
    "AR1": ("briefs", "AR1", None, None),
    "IF1 for F02": ("briefs", "IF1", "F02", None),
    "IF2 for F02": ("briefs", "IF2", "F02", None),
    "AR2 for F02": ("briefs", "AR2", "F02", None),
    "TM1 for F03": ("briefs", "TM1", "F03", None),
    "IF3 for F03": ("briefs", "IF3", "F03", None),
    "AR3 for F01": ("briefs", "AR3", "F01", None),
    "AR4 for F01": ("briefs", "AR4", "F01", None),
    "AR5 for F01": ("briefs", "AR5", "F01", None),
    "AR8 for F01": ("briefs", "AR8", "F01", None),
    "IF4 for F01": ("briefs", "IF4", "F01", None),
    "TM6 for F01": ("briefs", "TM6", "F01", None),
    "TM7 for v0.1": ("briefs", "TM7", "v0.1", None),
    "TM8 for v0.1": ("briefs", "TM8", "v0.1", None),
    "AR6 for P01": ("rules", "AR6", "P01", None),
    "AR5 on P01's refactor": ("rules", "AR5", "P01", REFACTOR),
}
CODE_TASK_IDS = ("DV1", "DV2", "DV3", "DV4", "DV5", "TE1", "TE2", "TE3", "TE4", "TE5", "TE6",
                 "TM2", "TM3", "TM4", "CR1")
# The PR's branch in the "changed" bench: a new test file, a changed one, a deleted one,
# a new source file, and a changed document.
CHANGED_FILES = {
    "tests/test_cli.py": '"""Tests of the command line."""\n\n\ndef test_cli_runs():\n'
                         '    """Runs."""\n    assert True\n',
    "tests/test_f01.py": '"""Tests."""\n\n\ndef test_f01_t01_counts():\n    """Counts."""\n'
                         "    assert 1 == 1\n",
    "tests/test_f07.py": None,
    "src/wordcount/f04.py": '"""Totals."""\n',
    "README.md": "# wordcount\n\nCounts words.\n",
}
CHANGED_SELECTED = ("test_cli.py", "test_f01.py")
RULES_CHANGED_FILES = {"tests/test_count.py": '"""Tests."""\n\n\ndef test_count_words():\n'
                                              '    """Counts."""\n    assert True\n',
                       "src/wordcount/count.py": '"""Count."""\n'}
CPP_TEST = ("#include <gtest/gtest.h>\n\n"
            "TEST(Counter, CountsWords) { EXPECT_EQ(1, 1); }\n\n"
            "TEST_F(CounterFixture, Empty) { EXPECT_TRUE(true); }\n\n"
            "TEST_P(CounterParam, Many) { EXPECT_TRUE(true); }\n")
CPP_SUITES = ("Counter\\.CountsWords", "CounterFixture\\.Empty", "CounterParam\\.Many")
CPP_CASES = {
    "DV2 for F01": ("DV2", "F01", None),
    "CR1 for F01": ("CR1", "F01", None),
    "TM3 for F01": ("TM3", "F01", None),
    "DV3 for bug B12": ("DV3", "B12", None),
}
CPP_IDS = {"DV2 for F01": "F01_T", "CR1 for F01": "F01_T", "TM3 for F01": "F01_T",
           "DV3 for bug B12": "B12_"}
TEAM_CASES = {"DV2 for F01": ("DV2", "F01", None), "CR1 for F01": ("CR1", "F01", None)}


def cases_of(name: str) -> dict:
    """The cases of the ``briefs`` or ``rules`` bench, from both tables: label to arguments."""
    found = {label: case[1:4] for label, case in CODE_CASES.items() if case[0] == name}
    found.update({label: case[1:] for label, case in NON_CODE_CASES.items() if case[0] == name})
    return found


def rule_steps() -> list:
    """A project with P01 fixed by cleanup PRs; its rules table holds the P rows only.

    ``rule_helpers`` copies the template's R rows into the table and checks which they
    are, and this step adds R26 to the template, so the R rows are left out.
    """
    return [rules_step(rules_kwargs={"with_r_rows": False})]


def cpp_steps() -> list:
    """A C/C++ project with F01 at stage 5 and bug B12 at step B."""
    return [base_step(base_files(lang="cpp")), *stages(F01, 4),
            bug_step("B12", "test", "Crash on empty history")]


def bench(name: str) -> Bench:
    """A bench shared by this file's tests, built on first use.

    Args:
        name: ``briefs``, ``rules``, ``changed``, ``rules changed``, ``cpp``,
            ``cpp changed``, or ``team``.

    Returns:
        The bench.
    """
    if name in _BENCHES:
        return _BENCHES[name]
    if name in ("briefs", "rules"):
        project = Project(brief_steps() if name == "briefs" else rule_steps())
        made = Bench(project.root, cases_of(name))
    elif name == "changed":
        project = Project(brief_steps())
        project.commit("[F04 3/6 mock] Report totals", CHANGED_FILES)
        made = Bench(project.root, {label: CODE_CASES[label][1:4] for label in
                                    ("DV1 for F04's mock", "CR1 for F01", "DV3 for bug B12",
                                     "TE5 for v0.1")})
    elif name == "rules changed":
        project = Project(rule_steps())
        project.commit(RULE_TEST_FIX, RULES_CHANGED_FILES)
        made = Bench(project.root, {"TE6 for P01": CODE_CASES["TE6 for P01"][1:4]})
    elif name in ("cpp", "cpp changed"):
        project = Project(cpp_steps())
        cases = dict(CPP_CASES)
        if name == "cpp changed":
            # The source file's TEST line must not count: it is no test file.
            project.commit(F01.title(5), {"tests/counter_test.cc": CPP_TEST,
                                          "src/count.cc": "// Not a test: TEST(Doc, Example).\n"
                                                          "int count() { return 0; }\n"})
            cases = {"DV2 for F01": CPP_CASES["DV2 for F01"]}
        made = Bench(project.root, cases)
    elif name == "team":
        project = Project([base_step(), *stages(F01, 4)])
        tree = add_team(project, "F01")
        made = Bench(tree, TEAM_CASES, homes={"main": project.root, "team": tree},
                     states=TEAM_STATES)
    else:
        raise KeyError(name)
    _BENCHES[name] = made
    return made


# ------------------------------------------------------------------- shapes

def raw_parts(command: str) -> tuple:
    """A pack step as ``(NAME=value words, program, target words, the other words)``."""
    prefix, rest = split_prefix(command)
    program, target, words = pack_words(rest)
    return tuple(prefix), program, tuple(target), tuple(words)


def normal(parts: tuple) -> tuple:
    """The parts with troy-check's words sorted, so the order of its options is free."""
    prefix, program, target, words = parts
    if TROY_CHECK in words:
        words = tuple(sorted(words))
    return prefix, program, target, words


def shapes(checks: Sequence[str]) -> list:
    """The checks as normal parts, in order."""
    return [normal(raw_parts(command)) for command in checks]


def pr_test(lang: str, selection: str) -> tuple:
    """The one run of the PR's tests (F07 design 6.1, F03 design 8.3 and 9.4)."""
    if lang == "python":
        return ("pytest", "-k", selection, "--junitxml=reports/junit-pr.xml", "||", "true")
    return ("ctest", "--preset", "coverage", "-R", selection, "--output-junit",
            "$PWD/reports/junit-pr.xml", "||", "true")


def role_troy_check(words: tuple, selection: Optional[str]) -> tuple:
    """troy-check's words above the limit: ``--junit reports/junit-pr.xml``, no ``--coverage``.

    Args:
        words: The full brief's troy-check words, in order.
        selection: The selection, or None when the role runs no test (no ``--junit``).

    Returns:
        The words.

    Raises:
        AssertionError: The full brief's troy-check lacks ``--junit`` or ``--coverage``.
    """
    words = list(words)
    if "--coverage" not in words or "--junit" not in words:
        raise AssertionError(f"the full brief's troy-check is not the full one: {words}")
    at = words.index("--coverage")
    del words[at:at + 2]
    at = words.index("--junit")
    if selection is None:
        del words[at:at + 2]
    else:
        words[at + 1] = JUNIT_PR
    return tuple(words)


def role_shapes(full_checks: Sequence[str], lang: str, selection: Optional[str]) -> list:
    """The role's checks above the limit, made from the full brief's checks (design 6.1).

    The pack's steps stay, in order, except the test and coverage steps, which become
    one run of the PR's tests (none without a selection); troy-check reads
    ``reports/junit-pr.xml`` without ``--coverage``. In a bug's PR A, the run with the model
    fix takes the same selection, and stays the full run without one (step S6 contract 8).

    Args:
        full_checks: The brief's checks at the limit.
        lang: ``python`` or ``cpp``.
        selection: The selection, unquoted, or None for an empty one.

    Returns:
        The expected checks as normal parts.
    """
    found = []
    for command in full_checks:
        prefix, program, target, words = raw_parts(command)
        if words in (PY_FULL_TEST, CPP_FULL_TEST):
            if selection is not None:
                found.append((prefix, program, target, pr_test(lang, selection)))
        elif words == PY_COVERAGE or words[:1] == ("gcovr",):
            continue
        elif words == PY_MODEL_TEST and selection is not None:
            found.append((prefix, program, target,
                          ("pytest", "-k", selection, MODEL_JUNIT, "||", "true")))
        elif TROY_CHECK in words:
            found.append(normal((prefix, program, target, role_troy_check(words, selection))))
        else:
            found.append((prefix, program, target, words))
    return found


def r26_sentence(seconds: str, which: Optional[str]) -> str:
    """The Task field's R26 sentence (F07 design 6.1, "The Task field").

    Args:
        seconds: The time as the sentence gives it, such as ``161.9``.
        which: ``<which>``, or None for an empty selection.

    Returns:
        The sentence.
    """
    run = (f"only this PR's tests: {which}, into reports/junit-pr.xml, and troy-check code "
           "without coverage") if which else NO_TEST
    return (f"The last full test run took {seconds} seconds, more than 100 (R26), so your "
            f"checks run {run}. {MAIN_SENTENCE}")


def which_of(item: str, selection_id: Optional[str], files: bool) -> Optional[str]:
    """``<which>`` of the sentence: by ID, by the changed test files, or None for neither."""
    if selection_id is not None:
        return WHICH_ID.format(id=item)
    return WHICH_FILES if files else None


def split_prompt(full: str, checks: Sequence[str], sentence: str) -> str:
    """The prompt above the limit, made from the full brief's prompt.

    The sentence follows the platform sentence in the Task field, and the checks
    under ``Checks to run:`` are the role's; nothing else changes.

    Args:
        full: The prompt at the limit.
        checks: The role's checks.
        sentence: The R26 sentence.

    Returns:
        The expected prompt.

    Raises:
        AssertionError: The full prompt has no platform sentence or no checks.
    """
    head, sep, rest = full.partition("\nItem: ")
    if head.count(D69) != 1:
        raise AssertionError(f"the platform sentence is not once in the Task field: {head!r}")
    lines = (head.replace(D69, f"{D69} {sentence}") + sep + rest).split("\n")
    if "Checks to run:" not in lines:
        raise AssertionError(f"no checks in the prompt: {full!r}")
    start = lines.index("Checks to run:") + 1
    end = start
    while end < len(lines) and lines[end].startswith("- "):
        end += 1
    return "\n".join(lines[:start] + [f"- {command}" for command in checks] + lines[end:])


def rest_of(report: dict) -> dict:
    """The report without the keys R26 may change."""
    return {key: value for key, value in report.items() if key not in REPORT_KEYS}


def full_troy_check(title: str, worktree: bool, cpp: bool = False) -> list:
    """troy-check's sorted words in the full brief."""
    words = ["python", TROY_CHECK, "code", "--base", "origin/main", "--title", title,
             "--junit", JUNIT, "--coverage", "reports/coverage.xml"]
    words += ["--doc-warnings", "reports/doxygen.log"] if cpp else []
    return sorted(words + (["--worktree"] if worktree else []))


def split_troy_check(title: str, worktree: bool, junit: bool = True, cpp: bool = False) -> list:
    """troy-check's sorted words above the limit: no ``--coverage``."""
    words = ["python", TROY_CHECK, "code", "--base", "origin/main", "--title", title]
    words += ["--junit", JUNIT_PR] if junit else []
    words += ["--doc-warnings", "reports/doxygen.log"] if cpp else []
    return sorted(words + (["--worktree"] if worktree else []))


# -------------------------------------------------------------------- cases

class SlowCase(FlowCase):
    """Reads a bench's briefs and compares them. It has no tests of its own."""

    def brief_report(self, name: str, state: str, label: str) -> dict:
        """A bench's report of one case in one state, which must be a successful brief."""
        report = self.report_of(bench(name).outs[(state, label)], 0, "brief")
        self.assertIsInstance(report.get("prompt"), str, label)
        self.assertIsInstance(report.get("checks"), list, label)
        return report

    def pr_check(self, checks: Sequence[str], first: str) -> str:
        """Asserts that one check runs ``first`` (``pytest`` or ``ctest``) into
        ``reports/junit-pr.xml``, and returns it."""
        found = [command for command in checks
                 if raw_parts(command)[3][:1] == (first,) and "junit-pr.xml" in command]
        self.assertEqual(len(found), 1, f"not one {first} step into {JUNIT_PR}: {checks}")
        return found[0]

    def assert_as_today(self, report: dict, full: dict, note: bool) -> None:
        """Asserts a brief that names the full suite: the full brief's, with a note or not.

        Args:
            report: The brief.
            full: The same brief below the limit.
            note: Whether a note must say why the full suite is named (no readable time).
        """
        self.assertNotIn("main_checks", report)
        self.assertEqual(report["checks"], full["checks"])
        self.assertEqual(report["prompt"], full["prompt"])
        self.assertEqual(rest_of(report), rest_of(full))
        if note:
            self.assertTrue(any("junit.xml" in str(text) for text in report["notes"]),
                            f"no note names {JUNIT}: {report['notes']}")
        else:
            self.assertEqual(report["notes"], full["notes"])

    def assert_split(self, slow: dict, full: dict, lang: str, selection: Optional[str],
                     sentence: Optional[str]) -> None:
        """Asserts a brief above the limit against the same brief at the limit.

        Args:
            slow: The brief above the limit.
            full: The same brief at the limit.
            lang: ``python`` or ``cpp``.
            selection: The selection, unquoted, or None for an empty one.
            sentence: The expected R26 sentence, or None to skip the prompt.
        """
        self.assertIn("main_checks", slow, f"no main_checks: {sorted(slow)}")
        self.assertEqual(slow["main_checks"], full["checks"])
        self.assertEqual(shapes(slow["checks"]), role_shapes(full["checks"], lang, selection))
        if sentence is not None:
            self.assertEqual(slow["prompt"], split_prompt(full["prompt"], slow["checks"],
                                                          sentence))
        self.assertEqual(rest_of(slow), rest_of(full))


class TimeTests(SlowCase):
    """The last full run's time from ``reports/junit.xml`` (design 6.1, "The time" and "No
    time, no change"), read by DV2's brief for F01."""

    LABEL = "DV2 for F01"

    @classmethod
    def setUpClass(cls):
        """Runs DV2 once in every state."""
        bench("briefs").run(list(STATES), [cls.LABEL])

    def dv2(self, state: str) -> dict:
        """DV2's report in one state."""
        return self.brief_report("briefs", state, self.LABEL)

    def assert_splits(self, state: str, seconds: Optional[str]) -> None:
        """Asserts that DV2 runs only F01's tests in a state, with the sentence's time."""
        slow, full = self.dv2(state), self.dv2("fast")
        sentence = None if seconds is None else r26_sentence(seconds, WHICH_ID.format(id="F01"))
        self.assert_split(slow, full, "python", "f01_t", sentence)

    def test_below_the_limit_names_the_full_suite(self):
        """12.5 seconds: the Python steps of today, troy-check with both reports, no note,
        no ``main_checks``, and no R26 sentence."""
        report = self.dv2("fast")
        self.assertNotIn("main_checks", report)
        self.assertEqual(report["notes"], [])
        checks = report["checks"]
        self.assertEqual([raw_parts(c)[3] for c in checks[:-1]],
                         [tuple(words) for words in python_rests(False)])
        self.assertEqual(sorted(troy_check_step(checks)),
                         full_troy_check(F01.title(5), worktree=True))
        self.assertNotIn("(R26)", report["prompt"])
        self.assertNotIn("junit-pr", report["prompt"])

    def test_no_report_names_the_full_suite_with_a_note(self):
        """No ``reports/junit.xml``: the brief of today, and a note that names the file."""
        report = self.dv2("none")
        self.assert_as_today(report, self.dv2("fast"), note=True)
        self.assertTrue(any(JUNIT in str(text) for text in report["notes"]), report["notes"])

    def test_exactly_100_seconds_is_as_today(self):
        """Planted bug ``>=`` for ``>``: 100 seconds, in one suite, in two of 50, or in a
        CTest root, is not more than 100: the brief of today, with no note."""
        for state in ("limit", "two at the limit", "ctest at the limit"):
            with self.subTest(state=state):
                self.assert_as_today(self.dv2(state), self.dv2("fast"), note=False)

    def test_just_above_the_limit_splits(self):
        """100.1 seconds: only F01's tests, ``main_checks``, and the sentence with 100.1."""
        self.assert_splits("above", "100.1")

    def test_time_is_the_sum_of_the_testsuites(self):
        """Two suites of 60 seconds under ``<testsuites>`` are 120 seconds: the brief splits,
        and the sentence gives 120."""
        self.assert_splits("two suites", None)
        self.assertRegex(task_field(self.dv2("two suites")["prompt"]),
                         r"The last full test run took 120(\.0+)? seconds, more than 100 \(R26\)")

    def test_a_root_testsuite_counts(self):
        """CTest's shape, one ``<testsuite>`` as the root, of 161.9 seconds: the brief splits."""
        self.assert_splits("ctest root", SLOW_SECONDS)

    def test_the_testsuites_elements_own_time_does_not_count(self):
        """``<testsuites time="300">`` around suites of 40 and 50 seconds: 90 seconds, the
        brief of today, with no note."""
        self.assert_as_today(self.dv2("outer time"), self.dv2("fast"), note=False)

    def test_unreadable_report_names_the_full_suite_with_a_note(self):
        """A report that is not XML, empty, without a time, or with a time that is no number:
        the brief of today, and a note about the report."""
        for state in UNREADABLE:
            with self.subTest(state=state):
                self.assert_as_today(self.dv2(state), self.dv2("fast"), note=True)

    def test_the_roles_own_report_never_counts(self):
        """Planted bug "the role's own report read as the time": a ``reports/junit-pr.xml`` of
        500 seconds without ``reports/junit.xml`` gives the brief of today with the note, and
        beside a fast ``reports/junit.xml`` the brief of today without one."""
        self.assert_as_today(self.dv2("pr only"), self.dv2("fast"), note=True)
        self.assert_as_today(self.dv2("pr and fast"), self.dv2("fast"), note=False)


class PythonSplitTests(SlowCase):
    """Above the limit in a Python project: the role's checks, ``main_checks``, the Task
    sentence, and the note (design 6.1, F03 design 8.3)."""

    LABELS = ("DV2 for F01", "CR1 for F01", "DV3 for bug B12", "TE1 for F05")

    @classmethod
    def setUpClass(cls):
        """Runs the four briefs below and above the limit."""
        bench("briefs").run(("fast", "slow"), cls.LABELS)

    def pair(self, label: str) -> tuple:
        """``(the brief above the limit, the same brief at 12.5 seconds)``."""
        return (self.brief_report("briefs", "slow", label),
                self.brief_report("briefs", "fast", label))

    def test_author_runs_only_the_prs_tests(self):
        """DV2: ruff, format, mypy, ``pytest -k f01_t --junitxml=reports/junit-pr.xml || true``,
        and troy-check with ``--junit reports/junit-pr.xml --worktree``; ``-k f01_t`` bare."""
        slow, _ = self.pair("DV2 for F01")
        checks = slow["checks"]
        self.assertEqual([raw_parts(c)[3] for c in checks[:-1]],
                         [("ruff", "check"), ("ruff", "format", "--check"), ("mypy",),
                          pr_test("python", "f01_t")])
        for command in checks:
            self.assertEqual(raw_parts(command)[2], ("-n", "wordcount"), command)
        self.assertIn(" -k f01_t --junitxml=reports/junit-pr.xml || true", checks[3])
        self.assertEqual(sorted(troy_check_step(checks)),
                         split_troy_check(F01.title(5), worktree=True))

    def test_reviewer_runs_troy_check_without_worktree(self):
        """CR1: the same steps, and troy-check without ``--worktree``."""
        slow, _ = self.pair("CR1 for F01")
        self.assertEqual(raw_parts(self.pr_check(slow["checks"], "pytest"))[3],
                         pr_test("python", "f01_t"))
        self.assertEqual(sorted(troy_check_step(slow["checks"])),
                         split_troy_check(F01.title(5), worktree=False))

    def test_bug_tests_are_selected_by_the_bug_prefix(self):
        """DV3 for B12: ``pytest -k b12_``, bare."""
        slow, _ = self.pair("DV3 for bug B12")
        command = self.pr_check(slow["checks"], "pytest")
        self.assertEqual(raw_parts(command)[3], pr_test("python", "b12_"))
        self.assertIn(" -k b12_ ", command)

    def test_role_runs_no_coverage(self):
        """Planted bug "coverage kept for the role": no ``coverage run``, no ``coverage xml``,
        and no ``--coverage`` in any check above the limit."""
        for label in self.LABELS:
            with self.subTest(case=label):
                slow, _ = self.pair(label)
                for command in slow["checks"]:
                    self.assertNotIn("coverage", command, command)
                self.assertIsNone(option_value(troy_check_step(slow["checks"]), "--coverage"))
                self.assertEqual(option_value(troy_check_step(slow["checks"]), "--junit"),
                                 JUNIT_PR)

    def test_role_never_writes_the_full_report(self):
        """Planted bug "the role told to write reports/junit.xml": the file is in no check and
        nowhere in the prompt above the limit."""
        for label in self.LABELS:
            with self.subTest(case=label):
                slow, _ = self.pair(label)
                for command in slow["checks"]:
                    self.assertNotIn(JUNIT, command)
                self.assertNotIn(JUNIT, slow["prompt"])
                self.assertIn(JUNIT_PR, slow["prompt"])

    def test_main_checks_hold_every_full_step(self):
        """Planted bug "main_checks missing a step": DV2's ``main_checks`` are ruff, format,
        mypy, the tests under coverage into ``reports/junit.xml``, the coverage XML, and
        troy-check with both reports."""
        slow, _ = self.pair("DV2 for F01")
        self.assertIn("main_checks", slow, f"no main_checks: {sorted(slow)}")
        main = slow["main_checks"]
        self.assertEqual([raw_parts(c)[3] for c in main[:-1]],
                         [tuple(words) for words in python_rests(False)])
        self.assertEqual(sorted(troy_check_step(main)),
                         full_troy_check(F01.title(5), worktree=True))

    def test_main_checks_are_the_full_brief_checks(self):
        """``main_checks`` are the checks that the same brief gives below the limit."""
        for label in self.LABELS:
            with self.subTest(case=label):
                slow, full = self.pair(label)
                self.assertIn("main_checks", slow, f"no main_checks: {sorted(slow)}")
                self.assertEqual(slow["main_checks"], full["checks"])

    def test_task_names_the_time_and_the_main_session(self):
        """The Task field gains the sentence after the platform sentence: 161.9 seconds, more
        than 100 (R26), the tests that start with the ID, reports/junit-pr.xml, and the main
        session's full suite."""
        for label, item in (("DV2 for F01", "F01"), ("CR1 for F01", "F01"),
                            ("DV3 for bug B12", "B12"), ("TE1 for F05", "F05")):
            with self.subTest(case=label):
                slow, full = self.pair(label)
                sentence = r26_sentence(SLOW_SECONDS, WHICH_ID.format(id=item))
                self.assertEqual(task_field(slow["prompt"]),
                                 task_field(full["prompt"]).replace(D69, f"{D69} {sentence}"))
                self.assertIn("161.9 seconds", slow["prompt"])
                self.assertIn("more than 100 (R26)", slow["prompt"])
                self.assertIn(MAIN_SENTENCE, slow["prompt"])

    def test_prompt_lists_the_role_checks(self):
        """The prompt's checks are the role's, and ``main_checks`` are not in it."""
        for label in self.LABELS:
            with self.subTest(case=label):
                slow, full = self.pair(label)
                sentence = r26_sentence(SLOW_SECONDS, WHICH_ID.format(id=slow["item"]))
                self.assertEqual(slow["prompt"], split_prompt(full["prompt"], slow["checks"],
                                                              sentence))

    def test_note_gives_the_time(self):
        """A note of the report gives the time, 161.9."""
        for label in self.LABELS:
            with self.subTest(case=label):
                slow, _ = self.pair(label)
                self.assertTrue(any(SLOW_SECONDS in str(text) for text in slow["notes"]),
                                slow["notes"])

    def test_below_the_limit_there_is_no_sentence(self):
        """At 12.5 seconds: no ``main_checks``, no R26 sentence, and no ``junit-pr``."""
        for label in self.LABELS:
            with self.subTest(case=label):
                _, full = self.pair(label)
                self.assertNotIn("main_checks", full)
                self.assertNotIn("(R26)", full["prompt"])
                self.assertNotIn(MAIN_SENTENCE, full["prompt"])
                self.assertNotIn("junit-pr", full["prompt"])


class EveryCodeTaskTests(SlowCase):
    """Every task of ``CODE_TASKS`` that a fixture reaches, with no report, at 100 seconds,
    and at 161.9 seconds (design 6.1, plan 4.2 "Which tasks")."""

    STATES = ("none", "limit", "slow")

    @classmethod
    def setUpClass(cls):
        """Runs every code case in the three states."""
        for name in ("briefs", "rules"):
            labels = [label for label, case in CODE_CASES.items() if case[0] == name]
            bench(name).run(cls.STATES, labels)

    def pair(self, label: str) -> tuple:
        """``(the brief at 161.9 seconds, the same brief at 100 seconds)``."""
        name = CODE_CASES[label][0]
        return (self.brief_report(name, "slow", label),
                self.brief_report(name, "limit", label))

    def sentence(self, label: str) -> str:
        """The R26 sentence of a case at 161.9 seconds (no changed test file)."""
        _, _, item, _, selection_id = CODE_CASES[label]
        return r26_sentence(SLOW_SECONDS, which_of(item, selection_id, files=False))

    def test_every_code_task_is_covered(self):
        """The cases reach DV1 to DV5, TE1 to TE6, TM2 to TM4, and CR1."""
        self.assertEqual(sorted({case[1] for case in CODE_CASES.values()}),
                         sorted(CODE_TASK_IDS))

    def test_checks_split_above_the_limit(self):
        """Planted bug "coverage kept for the role": each task's checks are its full checks
        with the test and coverage steps made one run of the PR's tests, and troy-check on
        ``reports/junit-pr.xml`` without ``--coverage``."""
        for label, (_, _, _, _, selection_id) in CODE_CASES.items():
            with self.subTest(case=label):
                slow, full = self.pair(label)
                self.assertEqual(shapes(slow["checks"]),
                                 role_shapes(full["checks"], "python", selection_id))

    def test_main_checks_are_the_full_checks(self):
        """Planted bug "main_checks missing a step": each task's ``main_checks`` are the
        checks that the same brief gives at 100 seconds."""
        for label in CODE_CASES:
            with self.subTest(case=label):
                slow, full = self.pair(label)
                self.assertIn("main_checks", slow, f"no main_checks: {sorted(slow)}")
                self.assertEqual(slow["main_checks"], full["checks"])

    def test_task_field_adds_the_r26_sentence(self):
        """The Task field is the full brief's with the sentence after the platform sentence."""
        for label in CODE_CASES:
            with self.subTest(case=label):
                slow, full = self.pair(label)
                self.assertEqual(task_field(slow["prompt"]),
                                 task_field(full["prompt"]).replace(
                                     D69, f"{D69} {self.sentence(label)}"))

    def test_prompt_is_the_full_prompt_with_the_role_checks(self):
        """Nothing else of the prompt changes: the new Task field and the role's checks."""
        for label in CODE_CASES:
            with self.subTest(case=label):
                slow, full = self.pair(label)
                self.assertEqual(slow["prompt"], split_prompt(full["prompt"], slow["checks"],
                                                              self.sentence(label)))

    def test_prompt_never_names_the_full_report(self):
        """Planted bug "the role told to write reports/junit.xml": no check and no line of
        the prompt names it above the limit."""
        for label in CODE_CASES:
            with self.subTest(case=label):
                slow, _ = self.pair(label)
                self.assertNotIn(JUNIT, slow["prompt"])
                for command in slow["checks"]:
                    self.assertNotIn(JUNIT, command)

    def test_authors_keep_worktree_and_reviewers_do_not(self):
        """DV and TE tasks run troy-check with ``--worktree``, TM and CR tasks without it."""
        for label, (_, task, _, _, _) in CODE_CASES.items():
            with self.subTest(case=label):
                slow, _ = self.pair(label)
                words = troy_check_step(slow["checks"])
                self.assertEqual("--worktree" in words, task[:2] in ("DV", "TE"), words)
                self.assertNotIn("--coverage", words)

    def test_note_gives_the_time(self):
        """A note of each report gives the time, 161.9."""
        for label in CODE_CASES:
            with self.subTest(case=label):
                slow, _ = self.pair(label)
                self.assertTrue(any(SLOW_SECONDS in str(text) for text in slow["notes"]),
                                slow["notes"])

    def test_other_report_keys_are_unchanged(self):
        """Task, role, item, stage, title, agent, Read first, Input, and Round stay."""
        for label in CODE_CASES:
            with self.subTest(case=label):
                slow, full = self.pair(label)
                self.assertEqual(rest_of(slow), rest_of(full))

    def test_at_the_limit_nothing_changes(self):
        """Planted bug ``>=`` for ``>``: at 100 seconds, no ``main_checks``, no note, the
        full test step, and no R26 sentence."""
        for label in CODE_CASES:
            with self.subTest(case=label):
                _, full = self.pair(label)
                self.assertNotIn("main_checks", full)
                self.assertEqual(full["notes"], [])
                self.assertIn(PY_FULL_TEST, [raw_parts(c)[3] for c in full["checks"]])
                self.assertNotIn("(R26)", full["prompt"])

    def test_no_report_is_as_today_with_a_note(self):
        """No ``reports/junit.xml``: each brief is the one at 100 seconds, with a note that
        names the file."""
        for label, case in CODE_CASES.items():
            with self.subTest(case=label):
                report = self.brief_report(case[0], "none", label)
                _, full = self.pair(label)
                self.assert_as_today(report, full, note=True)
                self.assertTrue(any(JUNIT in str(text) for text in report["notes"]),
                                report["notes"])


class NonCodeTaskTests(SlowCase):
    """Tasks outside ``CODE_TASKS`` read no time: their briefs and notes stay as they are."""

    STATES = ("none", "slow", "not xml")

    @classmethod
    def setUpClass(cls):
        """Runs every other task with no report, a slow one, and one that is not XML."""
        for name in ("briefs", "rules"):
            labels = [label for label, case in NON_CODE_CASES.items() if case[0] == name]
            bench(name).run(cls.STATES, labels)

    def test_reports_are_the_same_in_every_state(self):
        """The whole report, prompt and notes included, is the same in the three states,
        with no ``main_checks`` and no note about the report."""
        for label, case in NON_CODE_CASES.items():
            with self.subTest(case=label):
                reports = [self.brief_report(case[0], state, label) for state in self.STATES]
                for report in reports:
                    self.assertNotIn("main_checks", report)
                    self.assertEqual(report, reports[0])
                    self.assertFalse(any("junit" in str(text) for text in report["notes"]),
                                     report["notes"])
                self.assertNotIn("(R26)", reports[0]["prompt"])


class ChangedTestFileTests(SlowCase):
    """The test files that the branch changes against ``origin/main`` join the selection
    (design 6.1, "The selection"): added and changed ones by name, not deleted ones, and
    no file outside ``[paths] tests``."""

    CASES = {
        "DV1 for F04's mock": ("changed", "F04", "f04_t"),
        "CR1 for F01": ("changed", "F01", "f01_t"),
        "DV3 for bug B12": ("changed", "B12", "b12_"),
        "TE5 for v0.1": ("changed", "v0.1", None),
        "TE6 for P01": ("rules changed", "P01", None),
    }

    @classmethod
    def setUpClass(cls):
        """Runs the briefs of both benches at and above the limit."""
        bench("changed").run(("limit", "slow"))
        bench("rules changed").run(("limit", "slow"))

    def pair(self, label: str) -> tuple:
        """``(the brief at 161.9 seconds, the same brief at 100 seconds)``."""
        name = self.CASES[label][0]
        return (self.brief_report(name, "slow", label),
                self.brief_report(name, "limit", label))

    def selection(self, label: str) -> str:
        """The expected selection, unquoted."""
        name, _, selection_id = self.CASES[label]
        files = ("test_count.py",) if name == "rules changed" else CHANGED_SELECTED
        return " or ".join(([selection_id] if selection_id else []) + list(files))

    def test_selection_adds_the_changed_test_files(self):
        """``-k 'f04_t or test_cli.py or test_f01.py'``: the ID, then each added or changed
        test file's name, joined by ``or`` and quoted for the shell."""
        for label in self.CASES:
            with self.subTest(case=label):
                slow, _ = self.pair(label)
                command = self.pr_check(slow["checks"], "pytest")
                self.assertEqual(raw_parts(command)[3], pr_test("python", self.selection(label)))
                self.assertIn(f" -k {shlex.quote(self.selection(label))} ", command)

    def test_deleted_and_other_files_are_left_out(self):
        """The deleted ``tests/test_f07.py``, the source file, and the README are not in the
        selection."""
        for label in self.CASES:
            with self.subTest(case=label):
                slow, _ = self.pair(label)
                words = raw_parts(self.pr_check(slow["checks"], "pytest"))[3]
                selection = words[2] if len(words) > 2 else ""
                for name in ("test_f07", "f04.py", "README", "count.py"):
                    self.assertNotIn(name, selection.replace("test_count.py", ""))

    def test_one_file_without_an_id_stays_bare(self):
        """A rule's test fix that changes ``tests/test_count.py``: ``-k test_count.py``."""
        slow, _ = self.pair("TE6 for P01")
        self.assertIn(" -k test_count.py --junitxml=reports/junit-pr.xml || true",
                      self.pr_check(slow["checks"], "pytest"))

    def test_whole_split(self):
        """The checks, ``main_checks``, the prompt, and the rest of each report, with the
        sentence's ``<which>`` by ID or, without one, by the test files the PR changes."""
        for label, (_, item, selection_id) in self.CASES.items():
            with self.subTest(case=label):
                slow, full = self.pair(label)
                sentence = r26_sentence(SLOW_SECONDS, which_of(item, selection_id, files=True))
                self.assert_split(slow, full, "python", self.selection(label), sentence)

    def test_at_the_limit_the_changed_files_change_nothing(self):
        """At 100 seconds the brief names the full suite, with no ``main_checks``."""
        for label in self.CASES:
            with self.subTest(case=label):
                _, full = self.pair(label)
                self.assertNotIn("main_checks", full)
                self.assertIn(PY_FULL_TEST, [raw_parts(c)[3] for c in full["checks"]])


class NoSelectionTests(SlowCase):
    """A version or a rule has no ID: with no changed test file, the role runs no test, and
    troy-check gets no ``--junit`` (design 6.1, "The selection")."""

    LABELS = ("TE5 for v0.1", "CR1 for v0.1", "DV5 for P01", "TE6 for P01", "CR1 for P01",
              "TM2 for P01")

    @classmethod
    def setUpClass(cls):
        """Runs the version's and the rule's code briefs at and above the limit."""
        for name in ("briefs", "rules"):
            labels = [label for label in cls.LABELS if CODE_CASES[label][0] == name]
            bench(name).run(("limit", "slow"), labels)

    def pair(self, label: str) -> tuple:
        """``(the brief at 161.9 seconds, the same brief at 100 seconds)``."""
        name = CODE_CASES[label][0]
        return (self.brief_report(name, "slow", label),
                self.brief_report(name, "limit", label))

    def test_no_test_step(self):
        """No check runs ``pytest -k`` or the tests under coverage, and none writes
        ``reports/junit-pr.xml``."""
        for label in self.LABELS:
            with self.subTest(case=label):
                slow, _ = self.pair(label)
                self.assertIn("main_checks", slow, f"no main_checks: {sorted(slow)}")
                for command in slow["checks"]:
                    words = raw_parts(command)[3]
                    self.assertNotIn("-k", words, command)
                    self.assertNotIn("coverage", command, command)
                    self.assertNotIn("junit-pr", command, command)

    def test_troy_check_has_no_junit_and_no_coverage(self):
        """troy-check without ``--junit`` and ``--coverage``; authors keep ``--worktree``."""
        for label in self.LABELS:
            with self.subTest(case=label):
                slow, full = self.pair(label)
                title = option_value(troy_check_step(full["checks"]), "--title")
                worktree = CODE_CASES[label][1][:2] in ("DV", "TE")
                self.assertEqual(sorted(troy_check_step(slow["checks"])),
                                 split_troy_check(title, worktree, junit=False))

    def test_release_command_stays(self):
        """A version's release command, ``pytest version-tests ...``, ends both lists."""
        for label in ("TE5 for v0.1", "CR1 for v0.1"):
            with self.subTest(case=label):
                slow, full = self.pair(label)
                self.assertEqual(raw_parts(full["checks"][-1])[3][:2], ("pytest", "version-tests"))
                self.assertEqual(slow["checks"][-1], full["checks"][-1])

    def test_sentence_says_no_test(self):
        """The sentence's run is "no test: this PR has no ID and changes no test file yet"."""
        for label in self.LABELS:
            with self.subTest(case=label):
                slow, _ = self.pair(label)
                self.assertIn(r26_sentence(SLOW_SECONDS, None), task_field(slow["prompt"]))
                self.assertNotIn("only this PR's tests", slow["prompt"])

    def test_whole_split(self):
        """The checks, ``main_checks``, the prompt, and the rest of each report."""
        for label in self.LABELS:
            with self.subTest(case=label):
                slow, full = self.pair(label)
                self.assert_split(slow, full, "python", None, r26_sentence(SLOW_SECONDS, None))


class CppTests(SlowCase):
    """Above the limit in a C/C++ project (F03 design 9.4): ``ctest -R``, no gcovr, and
    troy-check with the Doxygen log and without ``--coverage``."""

    @classmethod
    def setUpClass(cls):
        """Runs the C/C++ briefs at and above the limit, with and without a changed test."""
        bench("cpp").run(("limit", "slow"))
        bench("cpp changed").run(("limit", "slow"))

    def pair(self, label: str, name: str = "cpp") -> tuple:
        """``(the brief at 161.9 seconds, the same brief at 100 seconds)``."""
        return (self.brief_report(name, "slow", label), self.brief_report(name, "limit", label))

    def test_ctest_runs_only_the_prs_tests(self):
        """DV2: ``ctest --preset coverage -R F01_T --output-junit "$PWD/reports/junit-pr.xml"
        || true``, ``-R F01_T`` bare."""
        slow, _ = self.pair("DV2 for F01")
        command = self.pr_check(slow["checks"], "ctest")
        self.assertEqual(raw_parts(command)[3], pr_test("cpp", "F01_T"))
        self.assertIn(' -R F01_T --output-junit "$PWD/reports/junit-pr.xml" || true', command)

    def test_bug_tests_are_selected_by_the_bug_prefix(self):
        """DV3 for B12: ``ctest -R B12_``."""
        slow, _ = self.pair("DV3 for bug B12")
        command = self.pr_check(slow["checks"], "ctest")
        self.assertEqual(raw_parts(command)[3], pr_test("cpp", "B12_"))
        self.assertIn(" -R B12_ ", command)

    def test_no_gcovr_and_troy_check_without_coverage(self):
        """Planted bug "coverage kept for the role": no gcovr step; troy-check reads
        ``--junit reports/junit-pr.xml --doc-warnings reports/doxygen.log`` without
        ``--coverage``; DV2 keeps ``--worktree``, CR1 and TM3 have none."""
        for label in CPP_CASES:
            with self.subTest(case=label):
                slow, full = self.pair(label)
                self.assertEqual([c for c in slow["checks"] if "gcovr" in c], [])
                title = option_value(troy_check_step(full["checks"]), "--title")
                worktree = CPP_CASES[label][0][:2] in ("DV", "TE")
                self.assertEqual(sorted(troy_check_step(slow["checks"])),
                                 split_troy_check(title, worktree, cpp=True))

    def test_changed_test_file_adds_its_tests(self):
        """A changed ``tests/counter_test.cc`` adds ``Suite\\.Name`` of each ``TEST``,
        ``TEST_F``, and ``TEST_P``, joined by ``|`` and quoted for the shell; the ``TEST``
        line in the changed ``src/count.cc``, no test file, adds nothing."""
        slow, _ = self.pair("DV2 for F01", "cpp changed")
        selection = "|".join(("F01_T",) + CPP_SUITES)
        command = self.pr_check(slow["checks"], "ctest")
        self.assertEqual(raw_parts(command)[3], pr_test("cpp", selection))
        self.assertIn(f" -R {shlex.quote(selection)} ", command)

    def test_whole_split(self):
        """The checks, ``main_checks``, the prompt, and the rest of each report."""
        cases = [(label, "cpp", CPP_IDS[label]) for label in CPP_CASES]
        cases.append(("DV2 for F01", "cpp changed", "|".join(("F01_T",) + CPP_SUITES)))
        for label, name, selection in cases:
            with self.subTest(case=label, bench=name):
                slow, full = self.pair(label, name)
                item = CPP_CASES[label][1]
                sentence = r26_sentence(SLOW_SECONDS, WHICH_ID.format(id=item))
                self.assert_split(slow, full, "cpp", selection, sentence)

    def test_at_the_limit_the_full_suite_stays(self):
        """At 100 seconds: ``ctest`` into ``reports/junit.xml``, gcovr, and no
        ``main_checks``."""
        for label in CPP_CASES:
            with self.subTest(case=label):
                _, full = self.pair(label)
                self.assertNotIn("main_checks", full)
                self.assertIn(CPP_FULL_TEST, [raw_parts(c)[3] for c in full["checks"]])
                self.assertEqual(len([c for c in full["checks"] if "gcovr" in c]), 1)


class TeamTests(SlowCase):
    """A team's worktree reads the main checkout's ``reports/junit.xml`` (design 6.1, F20),
    and ``main_checks`` carry the team's ``PYTHONPATH`` as its checks do."""

    @classmethod
    def setUpClass(cls):
        """Runs DV2 and CR1 in the team worktree in every state."""
        bench("team").run(list(TEAM_STATES))

    def report(self, state: str, label: str) -> dict:
        """The team brief of one case in one state."""
        return self.brief_report("team", state, label)

    def test_full_checks_carry_the_teams_pythonpath(self):
        """The fixture: below the limit, every team check starts ``PYTHONPATH=``."""
        for label in TEAM_CASES:
            with self.subTest(case=label):
                for command in self.report("full", label)["checks"]:
                    self.assertTrue(command.startswith("PYTHONPATH="), command)

    def test_team_reads_the_main_checkouts_report(self):
        """Planted bug "a team reading its own worktree's report": a slow report in the main
        checkout splits the team's brief, whether the worktree has none or a fast one."""
        for state in ("main slow", "main slow, team fast"):
            for label, (_, item, _) in TEAM_CASES.items():
                with self.subTest(state=state, case=label):
                    sentence = r26_sentence(SLOW_SECONDS, WHICH_ID.format(id=item))
                    self.assert_split(self.report(state, label), self.report("full", label),
                                      "python", "f01_t", sentence)

    def test_team_report_alone_does_not_split(self):
        """Planted bug "a team reading its own worktree's report": a slow report in the
        worktree only gives the full suite, with the note when the main checkout has none."""
        for label in TEAM_CASES:
            with self.subTest(case=label):
                full = self.report("full", label)
                self.assert_as_today(self.report("team slow", label), full, note=True)
                self.assert_as_today(self.report("team slow, main fast", label), full,
                                     note=False)

    def test_main_checks_carry_the_teams_pythonpath(self):
        """``main_checks`` start with the same ``PYTHONPATH=`` as the role's checks."""
        for label in TEAM_CASES:
            with self.subTest(case=label):
                slow = self.report("main slow", label)
                self.assertIn("main_checks", slow, f"no main_checks: {sorted(slow)}")
                prefixes = {raw_parts(c)[0] for c in slow["main_checks"] + slow["checks"]}
                self.assertEqual(len(prefixes), 1, prefixes)
                self.assertTrue(next(iter(prefixes))[0].startswith("PYTHONPATH="), prefixes)


def r_rows(path: Path) -> list:
    """The rows of a rules template whose first cell is an R ID, as lists of cells."""
    rows = []
    for line in path.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n"):
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if re.fullmatch(r"R\d{2}", cells[0]):
            rows.append(cells)
    return rows


class RulesTemplateTests(unittest.TestCase):
    """R26's row in ``troy-mode/templates/rules.md`` and its mirror (plan 4.2, issue #147)."""

    CASES = (("rules.md", RULE_EN, "Process", "troy-mode: the engine's brief"),
             ("rules.zh-CN.md", RULE_ZH, "流程", "troy-mode：引擎的 brief"))

    def test_r26_follows_r24(self):
        """One R26 row, after R24, with only R25 (still to come) between them."""
        for name, *_ in self.CASES:
            with self.subTest(template=name):
                ids = [row[0] for row in r_rows(TEMPLATES / name)]
                self.assertEqual(ids.count("R26"), 1, ids)
                self.assertIn("R24", ids)
                between = ids[ids.index("R24") + 1:ids.index("R26")]
                self.assertIn(between, ([], ["R25"]), ids)

    def test_r26_cells(self):
        """The issue's rule text, Process (流程), the engine's brief, troy-mode, and
        ``{{init-date}}``."""
        for name, text, kind, by in self.CASES:
            with self.subTest(template=name):
                row = next((row for row in r_rows(TEMPLATES / name) if row[0] == "R26"), None)
                self.assertIsNotNone(row, f"{name}: no R26 row")
                self.assertEqual(row, ["R26", text, kind, by, "troy-mode", "{{init-date}}"])


class SkillTests(unittest.TestCase):
    """The entry skill's "Local checks" and "Running a role" (plan 4.2, issue #147)."""

    @classmethod
    def setUpClass(cls):
        """Reads the skill's body once; an empty text when it does not exist."""
        text = SKILL.read_bytes().decode("utf-8").replace("\r\n", "\n") if SKILL.is_file() else ""
        cls.body = split_skill(text)[1]

    def test_local_checks_run_main_checks_with_a_long_limit_or_in_the_background(self):
        """"Local checks" names ``main_checks`` and a 10-minute limit or the background."""
        text = section(self.body, "### Local checks")
        self.assertNotEqual(text, "", "no section ### Local checks")
        self.assertIn("main_checks", text)
        self.assertRegex(text, r"(?i)10[- ]minute|600000|600,000|\bbackground\b")

    def test_running_a_role_names_the_prs_tests(self):
        """"Running a role" names R26, ``reports/junit-pr.xml``, or ``main_checks``."""
        text = section(self.body, "## Running a role")
        self.assertNotEqual(text, "", "no section ## Running a role")
        self.assertRegex(text, r"R26|reports/junit-pr\.xml|main_checks")


if __name__ == "__main__":
    unittest.main()
