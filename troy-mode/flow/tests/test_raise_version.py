"""raise-version: the engine writes the ``[version]`` PR's change (R28; the S7 contract 7).

Written from the S7 contract (section 7, and section 3 for the version files and their
version lines), tstack issue #149, and the plan after v0.2 (sections 4.7 and 5.2's S7 row)
before the code exists. Black-box: ``troy_flow.py raise-version --tag <tag> --repo <clone>
--json`` runs as a subprocess, with a fake gh that fails on every call, in a clone whose working
tree holds the files of each case. Each case snapshots every working-tree file before and after
the run, so a test sees each byte the command wrote, and nothing else.

- ``RaiseTests``: a version lower than the tag's is replaced in its version line and nothing
  else changes, in ``pyproject.toml``'s ``[project]``, a C/C++ ``CMakeLists.txt``'s ``project()``
  on one line or over several, and each ``[version] files`` entry, read from the working tree;
  patch tags; versions compared by their numbers; the JSON report's keys.
- ``BytesTests``: CRLF, a missing final newline, and the spacing of the line are kept.
- ``SkipTests``: nothing to raise, or no version file: ``skipped`` true, nothing written.
- ``ProblemTests``: a version file missing, without a version line, with two, or higher than
  the tag: exit 1 and no file written at all.
- ``OthersTests``: the other lines that hold an old version, as a whole version, in prototypes,
  tests, and source only, sorted, the version lines themselves left out.
- ``CommandTests``: nothing committed, no gh, ``--repo`` optional, the text report, and exit 2
  for a bad tag, a missing tag, and a folder that is no repository.

Planted bugs of the S7 contract (section 10) caught here:

- "versions compared as text (``0.10.0`` vs ``0.9.0``)": ``RaiseTests.test_versions_compare_
  as_numbers`` and ``ProblemTests.test_higher_by_number_is_a_problem``.
- "the Python version read outside ``[project]``": ``RaiseTests.test_only_the_project_table_
  counts`` and ``ProblemTests.test_version_only_in_another_table_is_a_problem``.
- "the CMake version only read on one line": ``RaiseTests.test_cpp_over_several_lines``,
  ``BytesTests.test_cpp_crlf_is_kept``, and ``SkipTests.test_cpp_holds_the_tag``.
- "``[version] files`` ignored by ... raise-version": ``RaiseTests.test_entries_are_raised_
  in_config_order`` and ``test_config_and_files_come_from_the_working_tree``.
- "raise-version writing some files when another has a problem": ``ProblemTests.test_nothing_
  is_written``.
- "raise-version losing CRLF": ``BytesTests.test_crlf_is_kept``, ``test_entry_crlf_is_kept``,
  and ``test_cpp_crlf_is_kept``.
- "raise-version raising a file to a version higher than it already held when the tag is lower
  (a problem, not a write)": ``ProblemTests.test_higher_version_is_a_problem`` and
  ``test_higher_by_number_is_a_problem``.
- "``others`` listing CHANGELOG.md or lock files, or missing a test file, a prototype, or a
  source file": ``OthersTests.test_others_lists_prototypes_tests_and_source``.
- "the old version matched inside ``10.1.0``": ``OthersTests.test_others_lists_prototypes_
  tests_and_source``.

On ``origin/main`` (fed3d27) there is no ``raise-version`` command, so the engine exits 2 and
every test fails, except ``CommandTests.test_bad_tags_exit_two``, ``test_missing_tag_exits_two``,
and ``test_not_a_repository_exits_two``, which pass there by design: an unknown command also
exits 2 and writes nothing.

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_raise_version.py" -v
"""

import unittest
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Sequence

from flow_helpers import (
    CONFIG, Fakes, FlowCase, Outcome, Project, base_files, base_step, crlf, new_dir,
    origin_repo, parallel, run_engine,
)
from version_file_helpers import (
    INIT_ENTRY, INIT_PATH, PLAIN_PATTERN, cmake_multi_line, cmake_one_line, init_text,
    project_config, pyproject, version_branch, version_title,
)

TAG = "v0.2.0"
VERSION_ENTRY = ("VERSION", PLAIN_PATTERN)
TWO_ENTRIES = [INIT_ENTRY, VERSION_ENTRY]
TOOL_AROUND = ('[tool.bumpver]\nversion = "0.1.0"\n\n'
               '[project]\nname = "wordcount"\nversion = "0.1.0"\n\n'
               '[tool.other]\nversion = "0.1.0"\n')
TOOL_ONLY = '[project]\nname = "wordcount"\n\n[tool.bumpver]\nversion = "0.1.0"\n'
TWO_INIT_LINES = '"""Counts words."""\n\n__version__ = "0.1.0"\n__version__ = "0.1.0"\n'


def project_files(lang: Optional[str] = "python", entries: Optional[Sequence] = None,
                  tests: Sequence[str] = (), extra: Optional[Mapping] = None,
                  comment: str = "", drop: Sequence[str] = ()) -> dict:
    """A project's files, with the pack's dependency patterns in its config.

    Args:
        lang: ``python``, ``cpp``, or None for no ``[lang]`` table.
        entries: The ``[version] files`` entries, or None for no ``[version]`` table.
        tests: More ``[paths] tests`` patterns.
        extra: More files, which replace the defaults of the same path.
        comment: A comment line for the top of the config, or "".
        drop: Paths to leave out. A C/C++ project leaves out ``base_files``'s
            ``pyproject.toml`` unless the case gives one.

    Returns:
        Paths mapped to content.
    """
    files = base_files(lang=lang, extra={CONFIG: project_config(lang, entries, tests, comment)})
    if lang == "cpp":
        files.pop("pyproject.toml")
    files.update(extra or {})
    for path in drop:
        files.pop(path)
    return files


@dataclass(frozen=True)
class Case:
    """One raise-version run.

    Attributes:
        files: The files committed on origin/main, as ``(path, content)`` pairs.
        tag: The ``--tag`` value, or None to leave the option out.
        working: Working-tree changes after the clone, as ``(path, content)`` pairs; None
            content deletes the file.
        json: Whether ``--json`` is given.
        repo_option: Whether ``--repo`` is given (from outside the clone); else the run
            starts in the clone.
    """

    files: tuple
    tag: Optional[str] = TAG
    working: tuple = ()
    json: bool = True
    repo_option: bool = True


def case(files: Mapping, tag: Optional[str] = TAG, working: Optional[Mapping] = None,
         **options) -> Case:
    """Builds a Case from mappings."""
    return Case(tuple(sorted(files.items())), tag, tuple(sorted((working or {}).items())),
                **options)


@dataclass
class Result:
    """A finished run and the clone around it.

    Attributes:
        out: The engine run.
        before: Every working-tree file's bytes before the run, by path.
        after: Every working-tree file's bytes after the run, by path.
        head_before: HEAD's ID before the run.
        head_after: HEAD's ID after the run.
        status_before: ``git status`` lines before the run.
        status_after: ``git status`` lines after the run.
        gh_calls: The gh calls the run made.
        mamba_calls: The mamba calls the run made.
    """

    out: Outcome
    before: dict
    after: dict
    head_before: str
    head_after: str
    status_before: list
    status_after: list
    gh_calls: list = field(default_factory=list)
    mamba_calls: list = field(default_factory=list)

    def changed(self) -> list:
        """The paths whose bytes the run changed, created, or removed, sorted."""
        return sorted(p for p in set(self.before) | set(self.after)
                      if self.before.get(p) != self.after.get(p))


def snapshot(root: Path) -> dict:
    """Every file of a working tree outside ``.git``, by ``/`` path, as bytes."""
    found = {}
    for path in Path(root).rglob("*"):
        rel = path.relative_to(root)
        if rel.parts[0] != ".git" and path.is_file():
            found[rel.as_posix()] = path.read_bytes()
    return found


def run(item: Case) -> Result:
    """Clones the case's origin, applies its working-tree changes, and runs raise-version."""
    project = Project([base_step(dict(item.files))])
    for rel, content in item.working:
        if content is None:
            project.remove(rel)
        else:
            project.write(rel, content)
    before, head, status = snapshot(project.root), project.head(), project.status_lines()
    fakes = Fakes(fail=True)
    args = ["raise-version"] + (["--tag", item.tag] if item.tag is not None else [])
    if item.repo_option:
        args += ["--repo", str(project.root)]
    if item.json:
        args.append("--json")
    out = run_engine(args, project.tmp if item.repo_option else project.root, fakes)
    return Result(out, before, snapshot(project.root), head, project.head(), status,
                  project.status_lines(), fakes.gh_calls(), fakes.mamba_calls())


CLI_TEXT = ('"""The command line."""\n'          # 1
            'VERSION = "0.1.0"\n'                # 2: listed
            "# Since v0.1.0, the same flags.\n"  # 3: listed
            "# Raised in version 0.1.0.\n"       # 4: listed
            "# Not 10.1.0,\n"                    # 5
            "# not 0.1.01,\n"                    # 6
            "# not 0.1.0.1,\n"                   # 7
            "# not 2.0.1.0,\n"                   # 8
            "# and not 0.2.0, the new one.\n"    # 9
            'NEXT = "0.1.0-dev"\n')              # 10: listed
PROTOTYPE = "# Main screen\n\n```text\n$ wc --version\nwordcount 0.1.0\n```\n"
WC_TEST = 'def test_f01_t02_counts():\n    """Counts."""\n    assert True\n'
WC_TEST_EDITED = WC_TEST + '\n\ndef test_f01_t03_version():\n    """Version."""\n' \
                           '    assert "0.1.0"\n'
OTHERS_FILES = project_files(entries=[INIT_ENTRY], tests=["checks/**"],
                             comment="0.1.0 was the first release", extra={
    "pyproject.toml": pyproject("0.1.0") + 'description = "Counts words; see 0.1.0"\n',
    INIT_PATH: init_text("0.1.0") + 'FIRST = "0.1.0"\n',
    "src/wordcount/cli.py": CLI_TEXT,
    "src/wordcount/notes.md": "Since 0.1.0.\n",
    "tests/test_cli.py": 'def test_f01_t01_version():\n    """Version."""\n'
                         '    assert VERSION == "0.1.0"\n',
    "tests/test_wc.py": WC_TEST,
    "version-tests/test_v0_1.py": '"""Version tests of v0.1."""\n\n# Released as v0.1.0.\n',
    "checks/test_extra.py": 'EXPECTED = "wordcount 0.1.0"\n',
    "docs/prototypes/main-screen.md": PROTOTYPE,
    "docs/prototypes/main-screen.run.toml": '[sections.version]\nexpect = "0.1.0"\n',
    "docs/prototypes/logo.png": b"\x89PNG\r\n\x1a\n\xff\xfe 0.1.0 \xc3\x28\n",
    "docs/notes.md": "Released 0.1.0.\n",
    "CHANGELOG.md": "# Changelog\n\n## v0.1.0 (2026-11-09)\n",
    "README.md": "# wordcount\n\nVersion 0.1.0.\n",
    "requirements.lock": "wordcount==0.1.0\n",
    "environment.yml": "dependencies:\n  - wordcount=0.1.0\n",
})
OTHERS_WORKING = {"tests/test_wc.py": WC_TEST_EDITED,
                  "src/wordcount/draft.py": 'DRAFT = "0.1.0"\n'}


def entries_files(py: str = "0.1.0", init: str = "0.1.0", plain: str = "0.1.0",
                  **more) -> dict:
    """A Python project with both entries, ``src/wordcount/__init__.py`` and ``VERSION``."""
    extra = {"pyproject.toml": pyproject(py), INIT_PATH: init_text(init), "VERSION": plain + "\n"}
    extra.update(more)
    return project_files(entries=TWO_ENTRIES, extra=extra)


def cpp_files(cmake: Optional[str], **more) -> dict:
    """A C/C++ project whose ``VERSION`` entry holds 0.1.0, with this CMakeLists.txt or none."""
    extra = {"VERSION": "0.1.0\n", **more}
    if cmake is not None:
        extra["CMakeLists.txt"] = cmake
    return project_files("cpp", entries=[VERSION_ENTRY], extra=extra)


CASES = {
    # Raising.
    "python": case(project_files()),
    "python patch": case(project_files(), "v0.1.1"),
    "python numbers": case(project_files(extra={"pyproject.toml": pyproject("0.9.0")}),
                           "v0.10.0"),
    "python tables": case(project_files(extra={"pyproject.toml": TOOL_AROUND})),
    "python header spaces": case(project_files(extra={
        "pyproject.toml": '  [project]  \nname = "wordcount"\nversion="0.1.0"\n'})),
    "cpp one line": case(project_files("cpp", extra={"CMakeLists.txt": cmake_one_line("0.1.0")})),
    "cpp multi-line": case(project_files("cpp",
                                         extra={"CMakeLists.txt": cmake_multi_line("0.1.0")})),
    "cpp upper case": case(project_files("cpp", extra={
        "CMakeLists.txt": "cmake_minimum_required(VERSION 3.25)\nPROJECT(textstats VERSION 0.1.0)\n"
    })),
    "cpp version before project": case(project_files("cpp", extra={
        "CMakeLists.txt": "cmake_minimum_required(VERSION 3.25.0)\n"
                          "project(textstats VERSION 0.1.0 LANGUAGES C CXX)\n"})),
    "entries": case(entries_files()),
    "one already held": case(project_files(entries=[INIT_ENTRY], extra={
        "pyproject.toml": pyproject("0.2.0"), INIT_PATH: init_text("0.1.0")})),
    "working tree": case(project_files(extra={INIT_PATH: init_text("0.1.0")}), working={
        CONFIG: project_config("python", [INIT_ENTRY]), "pyproject.toml": pyproject("0.1.5")}),
    # Bytes.
    "crlf": case(project_files(extra={"pyproject.toml": crlf(pyproject("0.1.0"))})),
    "no final newline": case(project_files(extra={
        "pyproject.toml": '[project]\nname = "wordcount"\nversion = "0.1.0"'})),
    "spacing": case(project_files(extra={
        "pyproject.toml": '[project]\nname = "wordcount"\nversion   =   "0.1.0"   \n'})),
    "entry crlf": case(project_files(entries=[INIT_ENTRY], extra={
        INIT_PATH: crlf(init_text("0.1.0"))})),
    "cpp crlf": case(project_files("cpp", extra={
        "CMakeLists.txt": crlf(cmake_multi_line("0.1.0"))})),
    # Skipped.
    "skipped": case(project_files(extra={"pyproject.toml": pyproject("0.2.0"),
                                         "src/wordcount/cli.py": CLI_TEXT})),
    "skipped entries": case(entries_files("0.2.0", "0.2.0", "0.2.0")),
    "skipped cpp": case(project_files("cpp",
                                      extra={"CMakeLists.txt": cmake_multi_line("0.2.0")})),
    "no version file": case(project_files(None)),
    # Problems: each case also holds a file that could be raised.
    "entry missing": case(project_files(entries=[INIT_ENTRY], drop=[INIT_PATH])),
    "entry without a version line": case(project_files(entries=[INIT_ENTRY])),
    "entry with two version lines": case(project_files(entries=[INIT_ENTRY],
                                                       extra={INIT_PATH: TWO_INIT_LINES})),
    "version only in another table": case(project_files(entries=[INIT_ENTRY], extra={
        "pyproject.toml": TOOL_ONLY, INIT_PATH: init_text("0.1.0")})),
    "pyproject missing": case(project_files(entries=[INIT_ENTRY], drop=["pyproject.toml"],
                                            extra={INIT_PATH: init_text("0.1.0")})),
    "higher": case(entries_files("0.3.0")),
    "higher by number": case(entries_files("0.10.0"), "v0.9.0"),
    "cpp missing": case(cpp_files(None)),
    "cpp without VERSION": case(cpp_files(cmake_one_line(None))),
    "cpp VERSION outside project": case(cpp_files(
        "cmake_minimum_required(VERSION 3.25.0)\nproject(textstats LANGUAGES C CXX)\n")),
    # Others.
    "others": case(OTHERS_FILES, working=OTHERS_WORKING),
    "two old versions": case(project_files(entries=[VERSION_ENTRY], extra={
        "VERSION": "0.1.1\n", "src/wordcount/cli.py": 'A = "0.1.0"\nB = "0.1.1"\nC = "0.1.2"\n'})),
    # The command.
    "text ok": case(project_files(), json=False),
    "text stopped": case(entries_files("0.3.0"), json=False),
    "no repo option": case(project_files(), repo_option=False),
}
PROBLEMS = ("entry missing", "entry without a version line", "entry with two version lines",
            "version only in another table", "pyproject missing", "higher", "higher by number",
            "cpp missing", "cpp without VERSION", "cpp VERSION outside project")
_RUNS: dict = {}


def runs() -> dict:
    """Runs every case once for the whole file, side by side."""
    if not _RUNS:
        for item in {c.files: c for c in CASES.values()}.values():
            origin_repo([base_step(dict(item.files))])
        names = list(CASES)
        _RUNS.update(zip(names, parallel(run, [CASES[name] for name in names])))
    return _RUNS


def entry(path: str, old: Optional[str], new: str, changed: bool) -> dict:
    """One entry of the report's ``files``."""
    return {"path": path, "from": old, "to": new, "changed": changed}


def other(path: str, line: int, kind: str) -> dict:
    """One entry of the report's ``others``, with its ``to`` by class (contract 7)."""
    to = {"prototype": "PM4", "tests": "TE5 or TE3", "source": "[rules]"}[kind]
    return {"path": path, "line": line, "class": kind, "to": to}


class RaiseCase(FlowCase):
    """Reads the shared runs."""

    @classmethod
    def setUpClass(cls):
        """Runs every case once."""
        cls.runs = runs()

    def result(self, name: str) -> Result:
        """One case's result."""
        return self.runs[name]

    def report(self, name: str, code: int = 0) -> dict:
        """One case's JSON report, with its exit code and the common keys checked."""
        return self.report_of(self.result(name).out, code, "raise-version")

    def assert_wrote(self, name: str, expected: Mapping[str, bytes]) -> dict:
        """Asserts exit 0, these exact bytes in these files, and no other file changed.

        Args:
            name: The case.
            expected: Each path the run must rewrite, mapped to its bytes after the run.

        Returns:
            The report.
        """
        report = self.report(name)
        result = self.result(name)
        for path, data in expected.items():
            self.assertEqual(result.after.get(path), data, path)
        self.assertEqual(result.changed(), sorted(expected))
        return report


def text_bytes(text: str) -> bytes:
    """UTF-8 bytes of a text, its LF line endings kept."""
    return text.encode("utf-8")


class RaiseTests(RaiseCase):
    """Contract 7, Raising: the version text in the version line, and nothing else."""

    def test_python_report(self):
        """``pyproject.toml`` holds 0.1.0, tag v0.2.0: the line becomes ``version = "0.2.0"``,
        and the report has every key of contract 7."""
        report = self.assert_wrote("python", {"pyproject.toml": text_bytes(pyproject("0.2.0"))})
        self.assertEqual({key: report.get(key) for key in (
            "tag", "version", "title", "branch", "files", "changed", "skipped", "others")}, {
            "tag": TAG, "version": "0.2.0", "title": version_title(TAG),
            "branch": version_branch(TAG),
            "files": [entry("pyproject.toml", "0.1.0", "0.2.0", True)],
            "changed": ["pyproject.toml"], "skipped": False, "others": []})
        self.assertEqual(report["problems"], [])

    def test_patch_tag(self):
        """``--tag v0.1.1`` raises 0.1.0 to 0.1.1, with the patch's title and branch."""
        report = self.assert_wrote("python patch",
                                   {"pyproject.toml": text_bytes(pyproject("0.1.1"))})
        self.assertEqual((report["version"], report["title"], report["branch"]),
                         ("0.1.1", version_title("v0.1.1"), version_branch("v0.1.1")))
        self.assertEqual(report["files"], [entry("pyproject.toml", "0.1.0", "0.1.1", True)])

    def test_versions_compare_as_numbers(self):
        """0.9.0 is lower than v0.10.0's 0.10.0, so it is raised.

        Planted bug caught: "versions compared as text".
        """
        report = self.assert_wrote("python numbers",
                                   {"pyproject.toml": text_bytes(pyproject("0.10.0"))})
        self.assertEqual(report["files"], [entry("pyproject.toml", "0.9.0", "0.10.0", True)])

    def test_only_the_project_table_counts(self):
        """``version = "0.1.0"`` in ``[tool.bumpver]`` before ``[project]`` and in
        ``[tool.other]`` after it: only ``[project]``'s line changes.

        Planted bug caught: "the Python version read outside ``[project]``".
        """
        self.assert_wrote("python tables", {"pyproject.toml": text_bytes(
            TOOL_AROUND.replace('name = "wordcount"\nversion = "0.1.0"',
                                'name = "wordcount"\nversion = "0.2.0"'))})

    def test_header_with_spaces_and_a_line_without_spaces(self):
        """``  [project]  `` is the table's header, and ``version="0.1.0"`` its version line."""
        self.assert_wrote("python header spaces", {"pyproject.toml": text_bytes(
            '  [project]  \nname = "wordcount"\nversion="0.2.0"\n')})

    def test_cpp_on_one_line(self):
        """``project(textstats VERSION 0.1.0 LANGUAGES C CXX)`` becomes ``VERSION 0.2.0``;
        ``cmake_minimum_required(VERSION 3.25)`` stays."""
        report = self.assert_wrote("cpp one line",
                                   {"CMakeLists.txt": text_bytes(cmake_one_line("0.2.0"))})
        self.assertEqual(report["files"], [entry("CMakeLists.txt", "0.1.0", "0.2.0", True)])

    def test_cpp_over_several_lines(self):
        """``project(textstats`` / ``  VERSION 0.1.0`` / ``  LANGUAGES C CXX)``: the second
        line is the version line.

        Planted bug caught: "the CMake version only read on one line".
        """
        self.assert_wrote("cpp multi-line",
                          {"CMakeLists.txt": text_bytes(cmake_multi_line("0.2.0"))})

    def test_cpp_project_in_capitals(self):
        """``PROJECT(textstats VERSION 0.1.0)``: the command in any case, the version right
        before ``)``."""
        self.assert_wrote("cpp upper case", {"CMakeLists.txt": text_bytes(
            "cmake_minimum_required(VERSION 3.25)\nPROJECT(textstats VERSION 0.2.0)\n")})

    def test_cpp_version_outside_project_stays(self):
        """``cmake_minimum_required(VERSION 3.25.0)`` comes before ``project(``: it stays."""
        self.assert_wrote("cpp version before project", {"CMakeLists.txt": text_bytes(
            "cmake_minimum_required(VERSION 3.25.0)\n"
            "project(textstats VERSION 0.2.0 LANGUAGES C CXX)\n")})

    def test_entries_are_raised_in_config_order(self):
        """The build file, then each ``[version] files`` entry in config order
        (``src/wordcount/__init__.py``, then ``VERSION``): all three raised, and ``files`` and
        ``changed`` in that order.

        Planted bug caught: "``[version] files`` ignored by ... raise-version".
        """
        report = self.assert_wrote("entries", {
            "pyproject.toml": text_bytes(pyproject("0.2.0")),
            INIT_PATH: text_bytes(init_text("0.2.0")), "VERSION": b"0.2.0\n"})
        self.assertEqual(report["files"], [entry("pyproject.toml", "0.1.0", "0.2.0", True),
                                           entry(INIT_PATH, "0.1.0", "0.2.0", True),
                                           entry("VERSION", "0.1.0", "0.2.0", True)])
        self.assertEqual(report["changed"], ["pyproject.toml", INIT_PATH, "VERSION"])
        self.assertIs(report["skipped"], False)

    def test_a_file_holding_the_tag_is_left_as_it_is(self):
        """``pyproject.toml`` already holds 0.2.0, the entry 0.1.0: only the entry changes."""
        report = self.assert_wrote("one already held",
                                   {INIT_PATH: text_bytes(init_text("0.2.0"))})
        self.assertEqual(report["files"], [entry("pyproject.toml", "0.2.0", "0.2.0", False),
                                           entry(INIT_PATH, "0.1.0", "0.2.0", True)])
        self.assertEqual((report["changed"], report["skipped"]), ([INIT_PATH], False))

    def test_config_and_files_come_from_the_working_tree(self):
        """The ``[version] files`` entry is only in the working tree's config, and
        ``pyproject.toml`` holds 0.1.5 there (0.1.0 at HEAD): both are read from the working
        tree.

        Planted bug caught: "``[version] files`` ignored by ... raise-version".
        """
        report = self.assert_wrote("working tree", {
            "pyproject.toml": text_bytes(pyproject("0.2.0")),
            INIT_PATH: text_bytes(init_text("0.2.0"))})
        self.assertEqual(report["files"], [entry("pyproject.toml", "0.1.5", "0.2.0", True),
                                           entry(INIT_PATH, "0.1.0", "0.2.0", True)])


class BytesTests(RaiseCase):
    """Contract 7, Raising: every other byte stays."""

    def test_crlf_is_kept(self):
        """A CRLF ``pyproject.toml`` stays CRLF.

        Planted bug caught: "raise-version losing CRLF".
        """
        self.assert_wrote("crlf", {"pyproject.toml": crlf(pyproject("0.2.0"))})

    def test_missing_final_newline_stays_missing(self):
        """A ``pyproject.toml`` without a final newline gets none."""
        self.assert_wrote("no final newline", {
            "pyproject.toml": b'[project]\nname = "wordcount"\nversion = "0.2.0"'})

    def test_spacing_of_the_line_is_kept(self):
        """``version   =   "0.1.0"   ``: only the version text changes."""
        self.assert_wrote("spacing", {
            "pyproject.toml": b'[project]\nname = "wordcount"\nversion   =   "0.2.0"   \n'})

    def test_entry_crlf_is_kept(self):
        """A CRLF ``[version] files`` entry stays CRLF, beside the LF ``pyproject.toml``.

        Planted bug caught: "raise-version losing CRLF".
        """
        self.assert_wrote("entry crlf", {INIT_PATH: crlf(init_text("0.2.0")),
                                         "pyproject.toml": text_bytes(pyproject("0.2.0"))})

    def test_cpp_crlf_is_kept(self):
        """A CRLF ``CMakeLists.txt`` with ``project(`` over three lines stays CRLF.

        Planted bugs caught: "raise-version losing CRLF" and "the CMake version only read on
        one line".
        """
        self.assert_wrote("cpp crlf", {"CMakeLists.txt": crlf(cmake_multi_line("0.2.0"))})


class SkipTests(RaiseCase):
    """Contract 7, Skipped: nothing written, ``ok`` true, ``skipped`` true, exit 0."""

    def assert_skipped(self, name: str, files: list) -> None:
        """Asserts a skipped run with these ``files`` entries, no change, and no others."""
        report = self.report(name)
        self.assertEqual((report["skipped"], report["changed"], report["others"]),
                         (True, [], []))
        self.assertEqual(report["files"], files)
        self.assertEqual(self.result(name).changed(), [])

    def test_every_file_holds_the_tag(self):
        """``pyproject.toml`` holds 0.2.0: skipped, and ``others`` is empty though a source
        file holds 0.1.0, since no version file held an old version."""
        self.assert_skipped("skipped", [entry("pyproject.toml", "0.2.0", "0.2.0", False)])

    def test_every_entry_holds_the_tag(self):
        """The build file and both entries hold 0.2.0: skipped."""
        self.assert_skipped("skipped entries", [
            entry("pyproject.toml", "0.2.0", "0.2.0", False),
            entry(INIT_PATH, "0.2.0", "0.2.0", False), entry("VERSION", "0.2.0", "0.2.0", False)])

    def test_cpp_holds_the_tag(self):
        """C/C++, ``VERSION 0.2.0`` on the second line of ``project(``: skipped."""
        self.assert_skipped("skipped cpp", [entry("CMakeLists.txt", "0.2.0", "0.2.0", False)])

    def test_no_version_file(self):
        """No ``[lang]`` and no ``[version]`` table: no version file, so skipped, although
        ``pyproject.toml`` holds 0.1.0."""
        self.assert_skipped("no version file", [])


class ProblemTests(RaiseCase):
    """Contract 7, Problems: exit 1, ``ok`` false, and no file written at all."""

    def test_each_problem_stops_the_run(self):
        """Every problem case: exit 1, ``ok`` false, and at least one problem."""
        for name in PROBLEMS:
            with self.subTest(case=name):
                report = self.report(name, 1)
                self.assertNotEqual(report["problems"], [])

    def test_nothing_is_written(self):
        """Every problem case leaves every file byte for byte, although each also holds a
        file that could be raised, and ``git status`` as it was.

        Planted bug caught: "raise-version writing some files when another has a problem".
        """
        for name in PROBLEMS:
            with self.subTest(case=name):
                self.report(name, 1)
                result = self.result(name)
                self.assertEqual(result.changed(), [])
                self.assertEqual(result.status_after, result.status_before)

    def test_higher_version_is_a_problem(self):
        """``pyproject.toml`` holds 0.3.0, the tag is v0.2.0: a problem, not a write.

        Planted bug caught: "raise-version raising a file to a version higher than it already
        held when the tag is lower".
        """
        self.report("higher", 1)
        self.assertEqual(self.result("higher").changed(), [])

    def test_higher_by_number_is_a_problem(self):
        """``pyproject.toml`` holds 0.10.0, the tag is v0.9.0: 0.10.0 is higher.

        Planted bugs caught: "versions compared as text" and "raise-version raising a file to a
        version higher than it already held when the tag is lower".
        """
        self.report("higher by number", 1)
        self.assertEqual(self.result("higher by number").changed(), [])

    def test_version_only_in_another_table_is_a_problem(self):
        """``[project]`` without a version line, ``[tool.bumpver]`` with one: no version line.

        Planted bug caught: "the Python version read outside ``[project]``".
        """
        self.report("version only in another table", 1)

    def test_cpp_without_version_names_the_file(self):
        """``project(textstats LANGUAGES C CXX)``, and ``VERSION`` only in
        ``cmake_minimum_required``: each a problem whose text names ``CMakeLists.txt``."""
        for name in ("cpp without VERSION", "cpp VERSION outside project"):
            with self.subTest(case=name):
                problems = self.report(name, 1)["problems"]
                self.assertTrue(any("CMakeLists.txt" in str(p) for p in problems), problems)


class OthersTests(RaiseCase):
    """Contract 7, others: lines that still hold an old version."""

    def test_others_lists_prototypes_tests_and_source(self):
        """Prototypes go to PM4, tests (built-in folders, ``version-tests/``, and the config's
        ``checks/**``) to TE5 or TE3, and source to ``[rules]``; sorted by path, then line.

        Not listed: the version files' own version lines, ``pyproject.toml`` (a dependency
        file), ``requirements.lock`` and ``environment.yml``, ``CHANGELOG.md``, ``README.md``,
        ``docs/notes.md``, a ``.md`` file under ``src/``, the config and the install record, a
        file that is not UTF-8, an untracked file, and versions inside ``10.1.0``, ``0.1.01``,
        ``0.1.0.1``, and ``2.0.1.0``. ``tests/test_wc.py`` is read from the working tree.

        Planted bugs caught: "``others`` listing CHANGELOG.md or lock files, or missing a test
        file, a prototype, or a source file" and "the old version matched inside ``10.1.0``".
        """
        report = self.report("others")
        self.assertEqual(report["others"], [
            other("checks/test_extra.py", 1, "tests"),
            other("docs/prototypes/main-screen.md", 5, "prototype"),
            other("docs/prototypes/main-screen.run.toml", 2, "prototype"),
            other(INIT_PATH, 4, "source"),
            other("src/wordcount/cli.py", 2, "source"),
            other("src/wordcount/cli.py", 3, "source"),
            other("src/wordcount/cli.py", 4, "source"),
            other("src/wordcount/cli.py", 10, "source"),
            other("tests/test_cli.py", 3, "tests"),
            other("tests/test_wc.py", 8, "tests"),
            other("version-tests/test_v0_1.py", 3, "tests"),
        ])

    def test_others_are_only_reported(self):
        """The run with others writes only the two version files' version lines."""
        self.assert_wrote("others", {
            "pyproject.toml": text_bytes(pyproject("0.2.0")
                                         + 'description = "Counts words; see 0.1.0"\n'),
            INIT_PATH: text_bytes(init_text("0.2.0") + 'FIRST = "0.1.0"\n')})

    def test_every_old_version_counts(self):
        """``pyproject.toml`` held 0.1.0 and ``VERSION`` 0.1.1: lines with either are listed,
        and 0.1.2 is not an old version."""
        report = self.report("two old versions")
        self.assertEqual(report["others"], [other("src/wordcount/cli.py", 1, "source"),
                                            other("src/wordcount/cli.py", 2, "source")])


class CommandTests(RaiseCase):
    """Contract 7: what the command touches, its options, and its text report."""

    def test_nothing_committed_and_no_gh(self):
        """HEAD stays, ``git status`` shows only the version files changed, and neither gh
        nor mamba is called."""
        result = self.result("entries")
        self.report("entries")
        self.assertEqual(result.head_after, result.head_before)
        self.assertEqual(result.status_before, [])
        self.assertEqual(result.status_after, sorted([" M pyproject.toml", f" M {INIT_PATH}",
                                                      " M VERSION"]))
        self.assertEqual((result.gh_calls, result.mamba_calls), ([], []))

    def test_repo_option_is_optional(self):
        """Run in the clone without ``--repo``: the clone's ``pyproject.toml`` is raised."""
        self.assert_wrote("no repo option", {"pyproject.toml": text_bytes(pyproject("0.2.0"))})

    def test_text_report_when_ok(self):
        """Without ``--json``: the first line is ``troy-flow raise-version: ok``."""
        out = self.result("text ok").out
        self.assertEqual(out.code, 0, out.describe())
        self.assertEqual(out.stdout.splitlines()[:1], ["troy-flow raise-version: ok"])

    def test_text_report_when_stopped(self):
        """Without ``--json``, a problem: ``troy-flow raise-version: stopped``, then a line
        starting ``problem``."""
        out = self.result("text stopped").out
        self.assertEqual(out.code, 1, out.describe())
        lines = out.stdout.splitlines()
        self.assertEqual(lines[:1], ["troy-flow raise-version: stopped"])
        self.assertTrue(any(line.startswith("problem") for line in lines[1:]), out.stdout)

    def test_bad_tags_exit_two(self):
        """A tag that is not ``vX.Y.Z``: exit 2, ``troy-flow: error:`` on stderr, and nothing
        written. Passes on origin/main by design."""
        project = Project([base_step(project_files())])
        before = snapshot(project.root)
        tags = ("0.2.0", "v0.2", "v0.2.0.1", "v0.02.0", "V0.2.0", "v0.2.x")
        outs = parallel(lambda tag: project.run("raise-version", "--tag", tag), tags)
        for tag, out in zip(tags, outs):
            with self.subTest(tag=tag):
                self.assert_exit(out, 2)
                self.assertTrue(out.stderr.startswith("troy-flow: error:"), out.stderr)
        self.assertEqual(snapshot(project.root), before)

    def test_missing_tag_exits_two(self):
        """No ``--tag``: exit 2. Passes on origin/main by design."""
        project = Project([base_step(project_files())])
        before = snapshot(project.root)
        self.assert_exit(project.run("raise-version"), 2)
        self.assertEqual(snapshot(project.root), before)

    def test_not_a_repository_exits_two(self):
        """A folder that is no git repository: exit 2, and its files stay. Passes on
        origin/main by design."""
        plain = new_dir("plain")
        for rel, content in (("pyproject.toml", pyproject("0.1.0")),
                             (CONFIG, project_config("python"))):
            path = plain / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode("utf-8"))
        before = snapshot(plain)
        out = run_engine(["raise-version", "--tag", TAG, "--repo", plain, "--json"], plain.parent,
                         Fakes(fail=True))
        self.assert_exit(out, 2)
        self.assertEqual(snapshot(plain), before)


if __name__ == "__main__":
    unittest.main()
