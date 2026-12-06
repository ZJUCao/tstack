"""The checks a brief asks a role to run (F07 design 6.1, F03 sections 8.3 and 9.4).

Each pack step runs in the project's environment through `mamba run`. Authors
of code and tests also check their own work with `troy-check code --worktree`
(D60), because they cannot commit. uv gets troy-init's cache folder when
UV_CACHE_DIR is not set (F06 design 5.4, D213, D289). When the full suite is
slow, a role runs only its PR's tests and the main session the full suite (R26).
In a bug's test PR, TE2, TM2, and CR1 also run the tests with the model fix, in
a copy outside the repository, and troy-check code checks that run (R27).
"""

import os
import re
import shlex
import shutil
from pathlib import Path, PurePosixPath

from troycheck.globs import matches_any
from troycheck.titles import parse_title
from troyinit.env import uv_cache_dir

from . import repo as git
from .errors import FlowError
from .repo import MAIN
from .requirements import FEATURE_ID
from .stages import feature_stage

# Tasks that run the pack's steps and troy-check code, and the authors among
# them, which check their own uncommitted work with --worktree (D60).
CODE_TASKS = ("DV1", "DV2", "DV3", "DV4", "DV5", "TE1", "TE2", "TE3", "TE4", "TE5", "TE6",
              "TM2", "TM3", "TM4", "CR1")
WORKTREE_TASKS = ("DV1", "DV2", "DV3", "DV4", "DV5", "TE1", "TE2", "TE3", "TE4", "TE5", "TE6")
# What a code task's brief says about a test that runs on another platform only (D69).
PLATFORM_SKIP = ("A test that the test plan runs only on another platform is skipped here, and "
                 "troy-check code reports it under R09 or R10; CI checks it, so name it in your "
                 "report and do not count it as a failure.")
PREFIX_VARIABLE = "TROY_MODE_ENV_PREFIX"
# The first mock's install, which points the environment at the checkout (F06 design 5.4).
INSTALL = "uv pip install -e . --no-deps"
TROY_CHECK = "python .troy-mode/checks/troy_check.py code --base origin/main --title {title} " \
             "--junit reports/junit.xml --coverage reports/coverage.xml"

_PYTHON = (
    "ruff check",
    "ruff format --check",
    "mypy",
    "coverage run -m pytest --junitxml=reports/junit.xml",
    "coverage xml -o reports/coverage.xml",
)
_CPP = (
    "cmake --preset coverage",
    "cmake --build --preset coverage",
    "clang-format --dry-run --Werror <changed C/C++ files>",
    "clang-tidy -p build/coverage --quiet <changed source files>",
    "cmake -E make_directory reports",
    "ctest --preset coverage --output-junit \"$PWD/reports/junit.xml\"",
    "gcovr --root . --filter 'include/' --filter 'src/' --exclude-throw-branches "
    "--exclude-unreachable-branches --cobertura reports/coverage.xml build/coverage",
    "doxygen .troy-mode/lang/cpp/Doxyfile",
)
# The release command: the version tests, which run on Troy's PC at release
# only (F08 design 5.3 and 5.5). TROY_VERSION_TESTS holds for one configure.
_PYTHON_RELEASE = ("pytest version-tests --junitxml=reports/version-junit.xml",)
_CPP_RELEASE = (
    "cmake --preset coverage -DTROY_VERSION_TESTS=ON",
    "cmake --build --preset coverage",
    "ctest --preset coverage -L version --output-junit \"$PWD/reports/version-junit.xml\"",
)
# Above R26's limit, a role runs only the PR's tests into reports/junit-pr.xml,
# in place of the pack's test and coverage steps (F07 design 6.1).
_PYTHON_FULL = ("coverage run -m pytest", "coverage xml")
_CPP_FULL = ("ctest --preset coverage --output-junit", "gcovr ")
_PYTHON_PR = "pytest -k {selection} --junitxml=reports/junit-pr.xml"
_CPP_PR = "ctest --preset coverage -R {selection} --output-junit \"$PWD/reports/junit-pr.xml\""
_FULL_REPORTS = " --junit reports/junit.xml --coverage reports/coverage.xml"
_PR_REPORT = " --junit reports/junit-pr.xml"
_PYTHON_TEST_FILE = re.compile(r"(test_[^/]*|[^/]*_test)\.py")
_CPP_TEST = re.compile(r"\bTEST(?:_F|_P)?\(\s*(\w+)\s*,\s*(\w+)\s*\)")
_BUG_ID = re.compile(r"B[1-9]\d*")
SLOW_SENTENCE = ("The last full test run took {seconds:.1f} seconds, more than 100 (R26), so your "
                 "checks run {what}. The main session runs the full suite, coverage, and "
                 "troy-check code.")
_SOME = ("only this PR's tests: {which}, into reports/junit-pr.xml, and troy-check code without "
         "coverage")
_NONE = "no test: this PR has no ID and changes no test file yet"
# R27: in a bug's test PR these tasks run the tests with the model fix, applied in a copy
# outside the repository that the brief calls <copy>, and troy-check code checks that run.
MODEL_TASKS = ("TE2", "TM2", "CR1")
_MODEL_PYTHON = "PYTHONPATH=<copy>/src {run} pytest{select} --junitxml=reports/model-junit.xml " \
                "|| true"
_MODEL_CPP = ("(cd <copy> && {run} cmake --preset coverage && {run} cmake --build --preset "
              "coverage && {run} ctest --preset coverage{select} --output-junit "
              "\"$OLDPWD/reports/model-junit.xml\") || true")
_MODEL_REPORTS = " --model-fix reports/model-fix.patch --model-junit reports/model-junit.xml"
# Steps whose exit code is ignored: troy-check decides which failures are
# allowed, and a failing version test is a finding of the release test.
_IGNORE_EXIT = ("coverage run -m pytest", "ctest ", "pytest version-tests", "pytest -k ")


def read_input(path: str | None) -> str | None:
    """Reads the --input-file text, or None without one.

    Raises:
        FlowError: The file cannot be read as UTF-8.
    """
    if path is None:
        return None
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise FlowError(f"cannot read {path}: {exc}") from exc


def find_mamba(notes: list[str]) -> str:
    """Finds mamba as troy-init does: the PATH, then $MAMBA_EXE (F06 design 5.4)."""
    found = shutil.which("mamba")
    if found:
        return found
    exe = os.environ.get("MAMBA_EXE")
    if exe and Path(exe).is_file():
        return exe
    notes.append("mamba is not on the PATH and $MAMBA_EXE is not set; the checks name it as "
                 "mamba.")
    return "mamba"


def run_prefix(config, folder_name: str, notes: list[str]) -> str:
    """Builds `<mamba> run -n <environment>`, or `-p <prefix>` with TROY_MODE_ENV_PREFIX."""
    mamba = shlex.quote(find_mamba(notes))
    prefix = os.environ.get(PREFIX_VARIABLE)
    if prefix:
        return f"{mamba} run -p {shlex.quote(prefix)}"
    environment = config.lang.get("environment")
    if not environment:
        environment = folder_name
        notes.append(f"The config at HEAD has no [lang] environment; the checks use {folder_name}.")
    return f"{mamba} run -n {shlex.quote(environment)}"


def uv_variables(shown: str | None = None) -> str:
    """The variables that a uv command starts with, before `mamba run` (D213, D289).

    Args:
        shown: A name to write in place of the cache folder, for text that
            shows no local path; None writes the folder, quoted for the shell.

    Returns:
        ``UV_LINK_MODE=copy``, followed by ``UV_CACHE_DIR=<folder>`` when the
        engine's environment has no ``UV_CACHE_DIR``, so the shell passes on a
        value that is set.
    """
    cache = uv_cache_dir()
    if not cache:
        return "UV_LINK_MODE=copy"
    return f"UV_LINK_MODE=copy UV_CACHE_DIR={shown or shlex.quote(cache)}"


def first_mock(subjects: list[str]) -> bool:
    """Tells whether no feature has merged a mock on origin/main yet."""
    return not any((feature_stage(s) or ("", 0))[1] == 3 for s in subjects)


def _commands(run: str, pack) -> list[str]:
    """Prefixes each step with `<mamba> run ...`, with `|| true` where the exit code is ignored."""
    return [f"{run} {step}" + (" || true" if step.startswith(_IGNORE_EXIT) else "")
            for step in pack]


def release_command(config, folder_name: str, notes: list[str]) -> list[str]:
    """The pack's release command: the version tests into reports/version-junit.xml."""
    run = run_prefix(config, folder_name, notes)
    pack = _PYTHON_RELEASE if config.lang.get("name") == "python" else _CPP_RELEASE
    return _commands(run, pack)


def release_test_steps(config, title: str, subjects: list[str], folder_name: str,
                       notes: list[str]) -> list[str]:
    """The release test's commands (F08 design 5.5).

    The pack's steps, troy-check code with the release PR's title on the
    commit, and the release command.
    """
    return (steps("CR1", config, title, subjects, folder_name, notes)
            + release_command(config, folder_name, []))


def pr_id(item: str | None) -> str | None:
    """The ID that starts the names of a PR's tests (R10): a feature's or a bug's, else None."""
    if item and (FEATURE_ID.fullmatch(item) or _BUG_ID.fullmatch(item)):
        return item
    return None


def _changed_tests(repo, config) -> list[str]:
    """The test files that the branch changes against origin/main, deleted ones left out."""
    if git.commit_of(repo, MAIN) is None:
        return []
    out = git.git(repo, "diff", "--name-only", "-z", "--diff-filter=d", f"{MAIN}...HEAD")
    return [path for path in out.split("\0") if path and matches_any(path, config.paths["tests"])]


def pr_selection(repo, config, item: str | None) -> str:
    """The `-k` or `-R` selection of the PR's tests (R26, F07 design 6.1).

    Args:
        repo: The brief's checkout, whose branch holds the PR.
        config: The config at HEAD.
        item: The brief's item.

    Returns:
        The PR's ID as R10 names start with it, and the test files that the
        branch changes: for Python each test file's name, joined with " or ",
        for C/C++ ``Suite\\.Name`` for each test the file defines, joined with
        "|". Empty without an ID and a changed test file.
    """
    python = config.lang.get("name") == "python"
    found = pr_id(item)
    tokens = [] if found is None else [found.lower() + ("_t" if found[0] == "F" else "_")]
    if not python:
        tokens = [token.upper() for token in tokens]
    for path in _changed_tests(repo, config):
        if python and _PYTHON_TEST_FILE.fullmatch(PurePosixPath(path).name):
            tokens.append(PurePosixPath(path).name)
        elif not python:
            text = git.read(repo, "HEAD", path) or ""
            tokens += [f"{suite}\\.{name}" for suite, name in _CPP_TEST.findall(text)]
    return (" or " if python else "|").join(dict.fromkeys(tokens))


def pr_sentence(seconds: float, item: str | None, selection: str) -> str:
    """The Task field's sentence above R26's limit (F07 design 6.1)."""
    found = pr_id(item)
    which = (f"the tests whose names start with {found} and those of the test files the PR "
             "changes" if found else "the tests of the test files the PR changes")
    what = _SOME.format(which=which) if selection else _NONE
    return SLOW_SENTENCE.format(seconds=seconds, what=what)


def _pack(lang: str | None, selection: str | None) -> tuple[str, ...]:
    """The pack's steps, with only the PR's tests when a selection is given (R26)."""
    pack = _PYTHON if lang == "python" else _CPP
    if selection is None:
        return pack
    full = _PYTHON_FULL if lang == "python" else _CPP_FULL
    test = (_PYTHON_PR if lang == "python" else _CPP_PR).format(selection=shlex.quote(selection))
    kept = [step for step in pack if not step.startswith(full)]
    if selection:
        kept.insert(next(i for i, step in enumerate(pack) if step.startswith(full)), test)
    return tuple(kept)


def model_run(task: str, lang: str | None, title: str, run: str,
              selection: str | None) -> str | None:
    """The line that runs the tests with a bug's model fix, or None outside bug PR A (R27).

    Args:
        task: The task ID; only TE2, TM2, and CR1 run it.
        lang: The config's [lang] name.
        title: The PR title: only a bug's test PR, "[B<n> A/B test] ...", has a model fix.
        run: The `<mamba> run ...` prefix.
        selection: R26's selection of the PR's tests, or None for the full suite.

    Returns:
        Python: the tests from the checkout with the copy's src first on
        PYTHONPATH. C/C++: the copy built with the coverage preset, then
        ctest. Either writes reports/model-junit.xml in the checkout.
    """
    parsed = parse_title(title) if title else None
    if task not in MODEL_TASKS or parsed is None or parsed.kind != "test":
        return None
    python = lang == "python"
    select = f" {'-k' if python else '-R'} {shlex.quote(selection)}" if selection else ""
    return (_MODEL_PYTHON if python else _MODEL_CPP).format(run=run, select=select)


def steps(task: str, config, title: str, subjects: list[str], folder_name: str,
          notes: list[str], version_tests: bool = False,
          selection: str | None = None) -> list[str]:
    """Lists the checks for one task.

    Args:
        task: The task ID.
        config: The config at HEAD.
        title: The PR title, for troy-check code.
        subjects: origin/main's subjects, to find the project's first mock.
        folder_name: The checkout folder's name, the environment when none is set.
        notes: Notes for the report; this adds to them.
        version_tests: The task works on a version's tests, so the release
            command follows (F08 design 5.3).
        selection: None for the full suite. Otherwise the PR's tests from
            pr_selection, above R26's limit: they run into
            reports/junit-pr.xml, and troy-check code reads that without
            coverage; an empty selection runs no test.

    Returns:
        The commands, empty for tasks that write or review documents.
    """
    if task not in CODE_TASKS:
        return []
    run = run_prefix(config, folder_name, notes)
    lang = config.lang.get("name")
    commands = _commands(run, _pack(lang, selection))
    if lang == "python" and task == "DV1" and first_mock(subjects):
        commands.insert(0, f"{uv_variables()} {run} {INSTALL}")
    rules = TROY_CHECK.format(title=shlex.quote(title))
    if selection is not None:
        rules = rules.replace(_FULL_REPORTS, _PR_REPORT if selection else "")
    if lang != "python":
        rules += " --doc-warnings reports/doxygen.log"
    if task in WORKTREE_TASKS:
        rules += " --worktree"
    model = model_run(task, lang, title, run, selection)
    if model:
        commands.append(model)
        rules += _MODEL_REPORTS
    commands.append(f"{run} {rules}")
    if version_tests:
        commands += release_command(config, folder_name, [])
    return commands
