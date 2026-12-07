"""Tests for R28 in ``troy-check pr``: the version files and the three checks (step S7
contract sections 3 and 4).

Written from the step S7 contract (sections 3 and 4), tstack issue #149 ("troycheck/version.py:
a ``[version]`` PR changes only version lines, all files hold the tag, greater than the base; a
``[docs] Release <tag>`` PR fails unless every version file holds the tag; any other PR fails if
a version changes"), and the plan after v0.2 (4.7, the S7 row of 5.2) before the code:

- The version files: the pack's build file by ``[lang] name`` (Python: ``pyproject.toml``'s
  ``version`` line inside ``[project]``; C/C++: ``VERSION X.Y.Z`` inside the first
  ``project(`` command of ``CMakeLists.txt``, on one line or over several), then each
  ``[version] files`` entry, whose ``pattern`` is searched in each line. A file holds a version
  when it exists and has exactly one version line with an ``X.Y.Z``; versions compare by their
  three numbers. The config comes from the merge base.
- R28 is one result after R22, ``pass`` or ``fail``, never ``warn`` or ``skip``.
- (a) ``[version] Raise the version to <tag>`` fails with no version file, a path that is not a
  version file (both paths of a rename), a changed line other than the version line or lines
  added or removed, a version file not holding the tag at the head, or a changed version file
  that held no version or one not lower than the tag at the base.
- (b) ``[docs] Release <tag>`` fails when a version file does not hold the tag, patches too.
- (c) Every other PR fails when a version file held a version at the base and holds another
  or none at the head; gaining one is fine.
- Each failing file is a detail with its path.

Planted bugs of contract section 10 caught here:

- "``v0.2.0`` compared with ``0.2.0``" (a correct ``[version]`` PR then fails, a correct release
  PR fails): every test of ``RaisePassTests``, ``ReleaseFormTests`` (every test),
  ``ReleaseTests.test_files_at_the_tag_pass``, ``ReleaseTests.test_patch_release_is_checked_
  the_same_way``, and ``ReleaseTests.test_release_of_v0_10_0``.
- "a dependency added beside the version passing R28":
  ``RaiseFailTests.test_dependency_added_beside_the_version_fails``, with
  ``test_line_added_or_removed_fails``, ``test_other_line_changed_fails``,
  ``test_cpp_other_line_of_project_changed_fails``, and ``test_entry_line_added_fails``.
- "R28 (c) not failing another PR that changes the version":
  ``OtherKindsTests.test_every_other_title_that_changes_the_version_fails`` and, in
  ``OtherPrTests``, ``test_impl_changing_the_version_fails``, ``test_init_version_change_fails``,
  ``test_unparsable_title_changing_the_version_fails``, ``test_refactor_removing_version_fails``,
  ``test_multi_line_version_change_fails``, and ``test_deleting_a_version_file_fails``.
- "a ``[version]`` PR missing a file (one of two version files left at the old version)
  passing": ``RaiseFailTests.test_a_version_file_left_at_the_old_version_fails`` and
  ``RaiseFailTests.test_build_file_left_at_the_old_version_fails`` (also
  ``test_listed_file_missing_fails`` and ``test_python_project_without_pyproject_fails``).
- "lowering passing": ``RaiseFailTests.test_lowering_fails``,
  ``RaiseFailTests.test_0_10_0_to_v0_9_0_fails``, and
  ``RaiseFailTests.test_keeping_the_version_fails``.
- "versions compared as text (``0.10.0`` vs ``0.9.0``)":
  ``RaisePassTests.test_0_9_0_to_v0_10_0_passes``, ``RaisePassTests.test_major_and_patch_
  raises_pass`` (1.9.0 to v1.10.0), and ``RaiseFailTests.test_0_10_0_to_v0_9_0_fails``.
- "the Python version read outside ``[project]``": ``ReleaseFormTests.test_python_forms``
  (the ``[tool]`` and ``[project.urls]`` cases), ``RaisePassTests.test_tool_table_version_
  is_not_a_version_line``, ``RaiseFailTests.test_tool_table_version_raised_instead_fails``,
  and ``OtherPrTests.test_tool_table_version_may_change``.
- "the CMake version only read on one line": ``ReleaseFormTests.test_cmake_forms`` (the
  multi-line cases), ``RaisePassTests.test_cpp_multi_line_passes``, and
  ``OtherPrTests.test_multi_line_version_change_fails``.
- "``[version] files`` ignored by the checks": ``RaisePassTests.test_python_and_init_
  raised_pass`` and the other entry tests of ``RaisePassTests``,
  ``RaiseFailTests.test_a_version_file_left_at_the_old_version_fails``,
  ``RaiseFailTests.test_listed_file_missing_fails``, ``ReleaseTests.test_a_stale_init_file_
  fails``, ``ReleaseFormTests.test_entry_forms``, ``OtherPrTests.test_init_version_change_
  fails``, ``OtherPrTests.test_deleting_a_version_file_fails``, and
  ``MergeBaseConfigTests.test_entry_added_in_the_pr_is_not_used``.

Not in the contract's list, but caught here: only the new path of a rename counted
(``RaiseFailTests.test_rename_counts_both_paths``).

On ``origin/main`` (``fed3d27``) every test fails: there is no R28 result, and configs with a
``[version]`` table stop troy-check with exit 2. None passes there by design.
"""

import re
import unittest

from helpers import CheckTestCase, parallel, pr_sandbox
from prefetch import PrefetchedCase, run_pr
from version_helpers import (
    CMAKELISTS, CPP_CONFIG, INIT, INIT_PATTERN, LOOSE_INIT_PATTERN, PACKAGE_JSON,
    PACKAGE_PATTERN, PLAIN_PATTERN, PY_CONFIG, PY_INIT_CONFIG, PYPROJECT, VERSION_FILE, cmake,
    config, init_file, multi_line, one_line, package_json, pyproject, raise_title, release_title,
)

V020 = raise_title("v0.2.0")
CHANGELOG = {"CHANGELOG.md": "# Changelog\n\n## v0.2.0\n\nNew things.\n"}
NO_PACK_VERSION = config(None, [(VERSION_FILE, PLAIN_PATTERN)])
TOOL_TABLE = '\n[tool.bumpver]\nversion = "5.0.0"\n'


def release(tag, base_files, cfg, changes=None):
    """Runs a release PR ``[docs] Release <tag>`` that changes only the changelog."""
    return run_pr(release_title(tag), changes or CHANGELOG, base_files=base_files, config=cfg)


class ReportShapeTests(PrefetchedCase):
    """R28 is one result after R22, pass or fail, never warn or skip (contract 4)."""

    def test_r28_follows_r22(self):
        """The JSON results hold R28 once, right after R22."""
        out = run_pr("[docs] Notes", {"docs/a.md": "a\n"})
        rules = [entry["rule"] for entry in (out.report or {}).get("results", [])]
        self.assertEqual(rules.count("R28"), 1, out.describe())
        self.assertEqual(rules.index("R28"), rules.index("R22") + 1, out.describe())

    def test_text_report_has_an_r28_line(self):
        """Without ``--json`` the report has a line ``pass R28 ...``."""
        out = run_pr("[docs] Notes", {"docs/a.md": "a\n"}, json_report=False)
        self.assertRegex(out.stdout, re.compile(r"^pass\s+R28\b", re.M), out.describe())

    def test_failing_text_line_names_the_file(self):
        """A failing R28 has a line ``fail R28 ...`` and names the stale file after it."""
        out = run_pr(release_title("v0.2.0"), CHANGELOG, base_files={PYPROJECT: pyproject()},
                     config=PY_CONFIG, json_report=False)
        self.assertRegex(out.stdout, re.compile(r"^fail\s+R28\b", re.M), out.describe())
        self.assertIn(PYPROJECT, out.stdout.split("R28", 1)[-1], out.describe())

    def test_never_skip_or_warn(self):
        """With no version file: a docs PR, a refactor, and a title of no kind pass R28."""
        cases = [("[docs] Notes", {"docs/a.md": "a\n"}), ("[refactor] Split", {"src/a.py": "x\n"}),
                 ("Notes", {"docs/a.md": "a\n"})]
        for title, changes in cases:
            with self.subTest(title=title):
                self.assert_rule(run_pr(title, changes), "R28", "pass")


class RaisePassTests(PrefetchedCase):
    """(a) A ``[version]`` PR that raises every version file to the tag, and nothing else."""

    def test_python_pyproject_raised_passes(self):
        """``pyproject.toml`` 0.1.0 to v0.2.0: R28 passes and the whole PR is clean."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0")},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "pass")
        self.assert_clean(out)

    def test_python_and_init_raised_pass(self):
        """``pyproject.toml`` and the ``[version] files`` entry both raised: R28 passes."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0"), INIT: init_file("0.2.0")},
                     base_files={PYPROJECT: pyproject("0.1.0"), INIT: init_file("0.1.0")},
                     config=PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_cpp_one_line_passes(self):
        """``project(textstats VERSION 0.1.0 LANGUAGES C CXX)`` raised to 0.2.0: R28 passes."""
        out = run_pr(V020, {CMAKELISTS: one_line("0.2.0")},
                     base_files={CMAKELISTS: one_line("0.1.0")}, config=CPP_CONFIG)
        self.assert_rule(out, "R28", "pass")
        self.assert_clean(out)

    def test_cpp_multi_line_passes(self):
        """``project()`` over three lines, its ``VERSION`` line raised: R28 passes."""
        out = run_pr(V020, {CMAKELISTS: multi_line("0.2.0")},
                     base_files={CMAKELISTS: multi_line("0.1.0")}, config=CPP_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_cpp_with_three_part_minimum_passes(self):
        """``cmake_minimum_required(VERSION 3.28.0)`` is outside ``project()``: R28 passes."""
        minimum = "cmake_minimum_required(VERSION 3.28.0)"
        base = cmake("project(textstats VERSION 0.1.0 LANGUAGES C CXX)", minimum)
        head = cmake("project(textstats VERSION 0.2.0 LANGUAGES C CXX)", minimum)
        out = run_pr(V020, {CMAKELISTS: head}, base_files={CMAKELISTS: base}, config=CPP_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_cpp_and_entry_raised_pass(self):
        """A C/C++ project with a ``VERSION`` file entry: both raised, R28 passes."""
        cfg = config("cpp", [(VERSION_FILE, PLAIN_PATTERN)])
        out = run_pr(V020, {CMAKELISTS: one_line("0.2.0"), VERSION_FILE: "0.2.0\n"},
                     base_files={CMAKELISTS: one_line("0.1.0"), VERSION_FILE: "0.1.0\n"},
                     config=cfg)
        self.assert_rule(out, "R28", "pass")

    def test_entry_only_passes(self):
        """No ``[lang]``, one ``[version] files`` entry: raising it passes R28."""
        out = run_pr(V020, {VERSION_FILE: "0.2.0\n"}, base_files={VERSION_FILE: "0.1.0\n"},
                     config=NO_PACK_VERSION)
        self.assert_rule(out, "R28", "pass")

    def test_0_9_0_to_v0_10_0_passes(self):
        """0.10.0 is higher than 0.9.0 by its numbers: R28 passes."""
        out = run_pr(raise_title("v0.10.0"), {PYPROJECT: pyproject("0.10.0")},
                     base_files={PYPROJECT: pyproject("0.9.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_major_and_patch_raises_pass(self):
        """0.9.9 to v1.0.0, and a patch 0.1.0 to v0.1.1: R28 passes."""
        for base, tag in (("0.9.9", "v1.0.0"), ("0.1.0", "v0.1.1"), ("1.9.0", "v1.10.0")):
            with self.subTest(tag=tag):
                out = run_pr(raise_title(tag), {PYPROJECT: pyproject(tag[1:])},
                             base_files={PYPROJECT: pyproject(base)}, config=PY_CONFIG)
                self.assert_rule(out, "R28", "pass")

    def test_unchanged_file_at_the_tag_is_fine(self):
        """``pyproject.toml`` already holds 0.2.0 and is not changed; the entry is raised."""
        out = run_pr(V020, {INIT: init_file("0.2.0")},
                     base_files={PYPROJECT: pyproject("0.2.0"), INIT: init_file("0.1.0")},
                     config=PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_crlf_entry_raised_passes(self):
        """A CRLF ``__init__.py`` raised with its CRLF kept: the pattern ending ``"$`` matches
        the line without its line ending, so R28 passes."""
        base = init_file("0.1.0", "\r\n").encode("utf-8")
        head = init_file("0.2.0", "\r\n").encode("utf-8")
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0"), INIT: head},
                     base_files={PYPROJECT: pyproject("0.1.0"), INIT: base},
                     config=PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_file_without_final_newline_passes(self):
        """A ``VERSION`` file ``0.1.0`` without a final newline raised to ``0.2.0``: pass."""
        out = run_pr(V020, {VERSION_FILE: b"0.2.0"}, base_files={VERSION_FILE: b"0.1.0"},
                     config=NO_PACK_VERSION)
        self.assert_rule(out, "R28", "pass")

    def test_tool_table_version_is_not_a_version_line(self):
        """A ``version`` line in ``[tool.bumpver]`` stays; ``[project]``'s is raised: pass."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0", tail=TOOL_TABLE)},
                     base_files={PYPROJECT: pyproject("0.1.0", tail=TOOL_TABLE)},
                     config=PY_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_project_header_with_spaces_passes(self):
        """The header written ``  [project]  ``: the version line is still found."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0", header="  [project]  ")},
                     base_files={PYPROJECT: pyproject("0.1.0", header="  [project]  ")},
                     config=PY_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_package_json_entry_passes(self):
        """An entry found by ``re.search`` in an indented line, raised: R28 passes."""
        cfg = config(None, [(PACKAGE_JSON, PACKAGE_PATTERN)])
        out = run_pr(V020, {PACKAGE_JSON: package_json("0.2.0")},
                     base_files={PACKAGE_JSON: package_json("0.1.0")}, config=cfg)
        self.assert_rule(out, "R28", "pass")


class RaiseFailTests(PrefetchedCase):
    """(a) Each way a ``[version]`` PR fails, with the failing files as detail paths."""

    def test_no_version_file_fails(self):
        """No ``[lang]`` and no ``[version] files``: a ``[version]`` PR fails R28."""
        out = run_pr(V020, {"src/app.py": "VERSION = '0.2.0'\n"},
                     base_files={"src/app.py": "VERSION = '0.1.0'\n"})
        self.assert_rule(out, "R28", "fail")
        self.assert_exit(out, 1)

    def test_other_source_file_fails(self):
        """A source file beside the version line fails on that file's path only."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0"), "src/wordcount/cli.py": "x = 1\n"},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", ["src/wordcount/cli.py"])
        self.assert_exit(out, 1)

    def test_docs_file_fails(self):
        """A changelog beside the version line fails R28 on it (and R02)."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0"), **CHANGELOG},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", ["CHANGELOG.md"])

    def test_deleted_other_file_fails(self):
        """Deleting a file that is not a version file fails on its path."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0"), "src/old.py": None},
                     base_files={PYPROJECT: pyproject("0.1.0"), "src/old.py": "x = 1\n"},
                     config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", ["src/old.py"])

    def test_rename_counts_both_paths(self):
        """A rename of ``src/a.py`` to ``src/b.py`` beside the raise fails on both paths."""
        out = run_pr(V020, {VERSION_FILE: "0.2.0\n"},
                     base_files={VERSION_FILE: "0.1.0\n", "src/a.py": "x = 1\ny = 2\nz = 3\n"},
                     config=NO_PACK_VERSION, renames=[("src/a.py", "src/b.py")])
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", ["src/a.py", "src/b.py"])

    def test_version_file_renamed_away_fails(self):
        """``VERSION`` renamed to ``VERSION.txt``: the new path is no version file, and
        ``VERSION`` no longer holds the tag; both are details."""
        out = run_pr(V020, {"VERSION.txt": "0.2.0\n"}, base_files={VERSION_FILE: "0.1.0\n"},
                     config=NO_PACK_VERSION, renames=[(VERSION_FILE, "VERSION.txt")])
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [VERSION_FILE, "VERSION.txt"])

    def test_dependency_added_beside_the_version_fails(self):
        """The version raised and ``rich`` added to ``dependencies``: fails on
        ``pyproject.toml``."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0", deps='"rich>=13"')},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])

    def test_line_added_or_removed_fails(self):
        """A line added after the version line, or one removed: fails on the file."""
        added = pyproject("0.2.0").replace('version = "0.2.0"\n',
                                           'version = "0.2.0"\ndescription = "Counts words"\n')
        removed = pyproject("0.2.0").replace('requires-python = ">=3.13"\n', "")
        blank = pyproject("0.2.0").replace('version = "0.2.0"\n', 'version = "0.2.0"\n\n')
        # A table appended at the end, and one removed from the end, were added after the planted
        # bug "lines compared only as far as the shorter file goes" survived.
        tail = "\n[tool.ruff]\nline-length = 100\n"
        appended = pyproject("0.2.0") + tail
        cases = (("added", added, None), ("removed", removed, None), ("blank added", blank, None),
                 ("appended at the end", appended, None),
                 ("removed from the end", pyproject("0.2.0"), pyproject("0.1.0") + tail))
        for label, head, base in cases:
            with self.subTest(change=label):
                out = run_pr(V020, {PYPROJECT: head},
                             base_files={PYPROJECT: base or pyproject("0.1.0")}, config=PY_CONFIG)
                self.assert_rule(out, "R28", "fail")
                self.assert_paths(out, "R28", [PYPROJECT])

    def test_other_line_changed_fails(self):
        """The version raised and ``requires-python`` changed: fails on the file."""
        head = pyproject("0.2.0").replace(">=3.13", ">=3.12")
        out = run_pr(V020, {PYPROJECT: head}, base_files={PYPROJECT: pyproject("0.1.0")},
                     config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])

    def test_cpp_other_line_of_project_changed_fails(self):
        """In the multi-line ``project()``, ``LANGUAGES`` changed too: fails on the file."""
        out = run_pr(V020, {CMAKELISTS: multi_line("0.2.0", "CXX")},
                     base_files={CMAKELISTS: multi_line("0.1.0")}, config=CPP_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [CMAKELISTS])

    def test_entry_line_added_fails(self):
        """A line added to a ``[version] files`` entry's file: fails on that file."""
        head = init_file("0.2.0") + "__author__ = \"Troy\"\n"
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0"), INIT: head},
                     base_files={PYPROJECT: pyproject("0.1.0"), INIT: init_file("0.1.0")},
                     config=PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [INIT])

    def test_a_version_file_left_at_the_old_version_fails(self):
        """``pyproject.toml`` raised, the ``[version] files`` entry left at 0.1.0: fails on
        the entry's path only."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0")},
                     base_files={PYPROJECT: pyproject("0.1.0"), INIT: init_file("0.1.0")},
                     config=PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [INIT])

    def test_build_file_left_at_the_old_version_fails(self):
        """The entry raised, ``CMakeLists.txt`` left at 0.1.0: fails on ``CMakeLists.txt``."""
        cfg = config("cpp", [(VERSION_FILE, PLAIN_PATTERN)])
        out = run_pr(V020, {VERSION_FILE: "0.2.0\n"},
                     base_files={CMAKELISTS: one_line("0.1.0"), VERSION_FILE: "0.1.0\n"},
                     config=cfg)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [CMAKELISTS])

    def test_listed_file_missing_fails(self):
        """A ``[version] files`` entry whose file does not exist fails on its path."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0")},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [INIT])

    def test_python_project_without_pyproject_fails(self):
        """A Python project with no ``pyproject.toml``: its build file holds no version."""
        out = run_pr(V020, {INIT: init_file("0.2.0")}, base_files={INIT: init_file("0.1.0")},
                     config=PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])

    def test_raised_past_the_tag_fails(self):
        """Tag v0.2.0 but the file raised to 0.3.0: fails on the file."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.3.0")},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])

    def test_lowering_fails(self):
        """0.3.0 lowered to v0.2.0: fails on the file."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0")},
                     base_files={PYPROJECT: pyproject("0.3.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])

    def test_0_10_0_to_v0_9_0_fails(self):
        """0.10.0 lowered to v0.9.0 (higher only as text): fails on the file."""
        out = run_pr(raise_title("v0.9.0"), {PYPROJECT: pyproject("0.9.0")},
                     base_files={PYPROJECT: pyproject("0.10.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])

    def test_keeping_the_version_fails(self):
        """The version line rewritten (``version="0.2.0"``) while it held 0.2.0 already: the
        version is not lower than the tag at the base, so it fails on the file."""
        head = pyproject(version_line='version="0.2.0"')
        out = run_pr(V020, {PYPROJECT: head}, base_files={PYPROJECT: pyproject("0.2.0")},
                     config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])

    def test_adding_version_where_none_was_fails(self):
        """``project(textstats LANGUAGES C CXX)`` given ``VERSION 0.2.0`` in a ``[version]`` PR:
        the file held no version at the base, so it fails (a ``[refactor]`` adds it)."""
        out = run_pr(V020, {CMAKELISTS: one_line("0.2.0")},
                     base_files={CMAKELISTS: one_line(None)}, config=CPP_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [CMAKELISTS])

    def test_tool_table_version_raised_instead_fails(self):
        """``[project]`` has no version; raising ``[tool.bumpver]``'s line is no raise: fails
        on ``pyproject.toml``."""
        base = pyproject(None, tail='\n[tool.bumpver]\nversion = "0.1.0"\n')
        head = pyproject(None, tail='\n[tool.bumpver]\nversion = "0.2.0"\n')
        out = run_pr(V020, {PYPROJECT: head}, base_files={PYPROJECT: base}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])


class ReleaseTests(PrefetchedCase):
    """(b) ``[docs] Release <tag>``: every version file holds the tag at the head."""

    def test_files_at_the_tag_pass(self):
        """``pyproject.toml`` and the entry hold 0.2.0: R28 passes and the PR is clean."""
        out = release("v0.2.0", {PYPROJECT: pyproject("0.2.0"), INIT: init_file("0.2.0")},
                      PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "pass")
        self.assert_clean(out)

    def test_stale_build_file_fails(self):
        """``pyproject.toml`` still at 0.1.0: fails on it."""
        out = release("v0.2.0", {PYPROJECT: pyproject("0.1.0")}, PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])
        self.assert_exit(out, 1)

    def test_a_stale_init_file_fails(self):
        """``pyproject.toml`` at 0.2.0, the entry at 0.1.0: fails on the entry only."""
        out = release("v0.2.0", {PYPROJECT: pyproject("0.2.0"), INIT: init_file("0.1.0")},
                      PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [INIT])

    def test_every_stale_file_is_a_detail(self):
        """Both files stale: both are details."""
        out = release("v0.2.0", {PYPROJECT: pyproject("0.1.0"), INIT: init_file("0.1.0")},
                      PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT, INIT])

    def test_higher_version_fails(self):
        """A file holding 0.3.0 for the release of v0.2.0 does not hold the tag: fails."""
        out = release("v0.2.0", {PYPROJECT: pyproject("0.3.0")}, PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])

    def test_no_version_file_passes(self):
        """No ``[lang]`` and no ``[version] files``: the release PR passes R28."""
        out = release("v0.2.0", {"src/app.py": "x = 1\n"}, None)
        self.assert_rule(out, "R28", "pass")

    def test_cpp_at_the_tag_passes_and_stale_fails(self):
        """``CMakeLists.txt`` at 0.2.0 passes; at 0.1.0 it fails on ``CMakeLists.txt``."""
        good = release("v0.2.0", {CMAKELISTS: one_line("0.2.0")}, CPP_CONFIG)
        stale = release("v0.2.0", {CMAKELISTS: one_line("0.1.0")}, CPP_CONFIG)
        self.assert_rule(good, "R28", "pass")
        self.assert_rule(stale, "R28", "fail")
        self.assert_paths(stale, "R28", [CMAKELISTS])

    def test_cpp_without_version_fails(self):
        """``project(textstats LANGUAGES C CXX)`` holds no version: the release fails."""
        out = release("v0.1.0", {CMAKELISTS: one_line(None)}, CPP_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [CMAKELISTS])

    def test_patch_release_is_checked_the_same_way(self):
        """``[docs] Release v0.1.1``: 0.1.1 passes, 0.1.0 fails on the file."""
        good = release("v0.1.1", {PYPROJECT: pyproject("0.1.1")}, PY_CONFIG)
        stale = release("v0.1.1", {PYPROJECT: pyproject("0.1.0")}, PY_CONFIG)
        self.assert_rule(good, "R28", "pass")
        self.assert_rule(stale, "R28", "fail")
        self.assert_paths(stale, "R28", [PYPROJECT])

    def test_release_of_v0_10_0(self):
        """``[docs] Release v0.10.0`` with 0.10.0 passes; with 0.9.0 it fails."""
        good = release("v0.10.0", {PYPROJECT: pyproject("0.10.0")}, PY_CONFIG)
        stale = release("v0.10.0", {PYPROJECT: pyproject("0.9.0")}, PY_CONFIG)
        self.assert_rule(good, "R28", "pass")
        self.assert_rule(stale, "R28", "fail")

    def test_title_without_a_tag_is_another_pr(self):
        """``[docs] Release v0.2`` names no tag, so it is check (c): stale files pass."""
        out = run_pr("[docs] Release v0.2", CHANGELOG, base_files={PYPROJECT: pyproject("0.1.0")},
                     config=PY_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_title_that_goes_on_after_the_tag_is_another_pr(self):
        """``[docs] Release v0.2.0 notes`` is not a release PR's title, which is the tag alone:
        check (c), so stale files pass. Added after the planted bug "the release title matched
        as a prefix" survived."""
        out = run_pr("[docs] Release v0.2.0 notes", CHANGELOG,
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "pass")


class ReleaseFormTests(PrefetchedCase):
    """Section 3's forms, seen through ``[docs] Release v0.1.0``: a file that holds 0.1.0
    passes R28, one that holds no version fails on its path."""

    def check_forms(self, cfg, path, holding, none):
        """Runs the release on each form and checks R28. (Not named ``assert_...``: the
        prefetch pass turns those off, and the runs inside must be collected.)"""
        for label, text in holding.items():
            with self.subTest(form=label):
                out = release("v0.1.0", {path: text}, cfg)
                self.assert_rule(out, "R28", "pass")
        for label, text in none.items():
            with self.subTest(form=label):
                out = release("v0.1.0", {path: text} if text is not None else {"x.txt": "x\n"},
                              cfg)
                self.assert_rule(out, "R28", "fail")
                self.assert_paths(out, "R28", [path])

    def test_cmake_forms(self):
        """One line, over several lines (``VERSION`` on any of them), ``PROJECT`` in capitals,
        a space before ``(``, ``VERSION`` before ``)``, and the first ``project(`` only, hold
        0.1.0; no ``VERSION``, ``VERSION`` outside ``project()``, ``version`` in lower case,
        two numbers or four, and no file hold none."""
        holding = {
            "one line": one_line("0.1.0"),
            "three lines": multi_line("0.1.0"),
            "version on the first line": cmake("project(textstats VERSION 0.1.0\n"
                                               "  LANGUAGES C CXX)"),
            "version on the closing line": cmake("project(textstats\n  LANGUAGES C CXX\n"
                                                 "  VERSION 0.1.0)"),
            "capitals": cmake("PROJECT(textstats VERSION 0.1.0 LANGUAGES C CXX)"),
            "indented, space before the parenthesis": cmake("  project (textstats VERSION "
                                                            "0.1.0)"),
            "version right before the parenthesis": cmake("project(textstats VERSION 0.1.0)"),
            "three-part minimum": cmake("project(textstats VERSION 0.1.0 LANGUAGES C CXX)",
                                        "cmake_minimum_required(VERSION 3.28.0)"),
            "a later project() command": one_line("0.1.0") + "project(other VERSION 9.9.9)\n",
        }
        none = {
            "no VERSION": one_line(None),
            "VERSION outside project()": one_line(None) + (
                "set_target_properties(textstats PROPERTIES VERSION 0.1.0)\n"),
            "lower-case version": cmake("project(textstats version 0.1.0 LANGUAGES C CXX)"),
            "two numbers": cmake("project(textstats VERSION 0.1 LANGUAGES C CXX)"),
            "four numbers": cmake("project(textstats VERSION 0.1.0.4 LANGUAGES C CXX)"),
            "no file": None,
        }
        self.check_forms(CPP_CONFIG, CMAKELISTS, holding, none)

    def test_python_forms(self):
        """``[project]``'s version line with or without spaces, a header with spaces around it,
        ``[project]`` after a ``[tool]`` table, and a ``[tool]`` table's version line beside it
        hold 0.1.0; no version line in ``[project]`` (one only in ``[tool]`` or
        ``[project.urls]``), two, ``0.1``, ``0.1.0rc1``, and no file hold none."""
        tool_first = ('[tool.bumpver]\nversion = "5.0.0"\n\n[project]\nname = "wordcount"\n'
                      'version = "0.1.0"\n')
        holding = {
            "standard": pyproject("0.1.0"),
            "no spaces": pyproject(version_line='version="0.1.0"'),
            "spaces and a trailing space": pyproject(version_line='version   =   "0.1.0"  '),
            "header with spaces": pyproject("0.1.0", header="  [project]  "),
            "after a tool table": tool_first,
            "beside a tool table's version": pyproject("0.1.0", tail=TOOL_TABLE),
        }
        none = {
            "no version line": pyproject(None),
            "only in a tool table": pyproject(None, tail='\n[tool.bumpver]\nversion = "0.1.0"\n'),
            "only in project.urls": pyproject(None, tail='\n[project.urls]\nversion = "0.1.0"\n'),
            "two version lines": pyproject(version_line='version = "0.1.0"\nversion = "0.1.0"'),
            "two numbers": pyproject("0.1"),
            "a pre-release": pyproject("0.1.0rc1"),
            "no file": None,
        }
        self.check_forms(PY_CONFIG, PYPROJECT, holding, none)

    def test_entry_forms(self):
        """A ``[version] files`` entry: one matching line holds 0.1.0, CRLF included; two
        matching lines, no match, a group that is no X.Y.Z, and no file hold none."""
        cfg = config(None, [(INIT, LOOSE_INIT_PATTERN)])
        holding = {
            "one line": init_file("0.1.0"),
            "CRLF": init_file("0.1.0", "\r\n").encode("utf-8"),
        }
        none = {
            "two lines": init_file("0.1.0") + '__version__ = "0.1.0"\n',
            "no match": '"""wordcount counts words."""\n',
            "not three numbers": init_file("0.1.0rc1"),
            "no file": None,
        }
        self.check_forms(cfg, INIT, holding, none)

    def test_strict_entry_forms(self):
        """The contract's example pattern ending ``"$``, on a CRLF file, holds 0.1.0; an
        indented ``package.json`` line holds it through ``re.search``."""
        crlf = init_file("0.1.0", "\r\n").encode("utf-8")
        self.check_forms(config(None, [(INIT, INIT_PATTERN)]), INIT, {"CRLF": crlf}, {})
        self.check_forms(config(None, [(PACKAGE_JSON, PACKAGE_PATTERN)]), PACKAGE_JSON,
                          {"indented": package_json("0.1.0")}, {})


class OtherPrTests(PrefetchedCase):
    """(c) Every other PR: a version file that held a version must hold the same one."""

    def test_impl_changing_the_version_fails(self):
        """``[F04 5/6 impl]`` raising ``pyproject.toml``'s version: fails on it."""
        out = run_pr("[F04 5/6 impl] Count words", {PYPROJECT: pyproject("0.2.0")},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])
        self.assert_exit(out, 1)

    def test_init_version_change_fails(self):
        """``[F04 5/6 impl]`` changing the ``[version] files`` entry's version: fails on it."""
        out = run_pr("[F04 5/6 impl] Count words", {INIT: init_file("0.2.0")},
                     base_files={PYPROJECT: pyproject("0.1.0"), INIT: init_file("0.1.0")},
                     config=PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [INIT])

    def test_unparsable_title_changing_the_version_fails(self):
        """A title of no kind (``Bump the version``) changing the version: fails on the file."""
        out = run_pr("Bump the version", {PYPROJECT: pyproject("0.2.0")},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [PYPROJECT])

    def test_refactor_removing_version_fails(self):
        """``[refactor]`` dropping ``VERSION`` from ``project()``: held one, holds none: fails."""
        out = run_pr("[refactor] Tidy CMake", {CMAKELISTS: one_line(None)},
                     base_files={CMAKELISTS: one_line("0.1.0")}, config=CPP_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [CMAKELISTS])

    def test_refactor_adding_version_passes(self):
        """``[refactor]`` adding ``VERSION 0.1.0`` where ``project()`` had none: passes."""
        out = run_pr("[refactor] Add the version to CMake", {CMAKELISTS: one_line("0.1.0")},
                     base_files={CMAKELISTS: one_line(None)}, config=CPP_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_multi_line_version_change_fails(self):
        """``[refactor]`` changing the ``VERSION`` line of a multi-line ``project()``: fails."""
        out = run_pr("[refactor] Tidy CMake", {CMAKELISTS: multi_line("0.2.0")},
                     base_files={CMAKELISTS: multi_line("0.1.0")}, config=CPP_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [CMAKELISTS])

    def test_deleting_a_version_file_fails(self):
        """``[F04 5/6 impl]`` deleting the entry's file, which held 0.1.0: fails on it."""
        out = run_pr("[F04 5/6 impl] Count words", {INIT: None},
                     base_files={PYPROJECT: pyproject("0.1.0"), INIT: init_file("0.1.0")},
                     config=PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "fail")
        self.assert_paths(out, "R28", [INIT])

    def test_adding_a_version_file_passes(self):
        """``[F04 3/6 mock]`` adding the entry's file with 0.1.0, where none was: passes."""
        out = run_pr("[F04 3/6 mock] Count words", {INIT: init_file("0.1.0")},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_other_lines_of_a_version_file_may_change(self):
        """``[F04 5/6 impl]`` adding a dependency, the version kept: passes."""
        out = run_pr("[F04 5/6 impl] Count words", {PYPROJECT: pyproject("0.1.0", '"rich"')},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_tool_table_version_may_change(self):
        """``[project]`` has no version, so ``[tool.bumpver]``'s line changing is no version
        change: passes."""
        base = pyproject(None, tail='\n[tool.bumpver]\nversion = "0.1.0"\n')
        head = pyproject(None, tail='\n[tool.bumpver]\nversion = "0.2.0"\n')
        out = run_pr("[F04 5/6 impl] Count words", {PYPROJECT: head},
                     base_files={PYPROJECT: base}, config=PY_CONFIG)
        self.assert_rule(out, "R28", "pass")

    def test_stale_files_pass_in_another_pr(self):
        """A docs PR in a project whose files hold 0.1.0, changing none: passes."""
        out = run_pr("[docs] Notes", {"docs/a.md": "a\n"},
                     base_files={PYPROJECT: pyproject("0.1.0"), INIT: init_file("0.1.0")},
                     config=PY_INIT_CONFIG)
        self.assert_rule(out, "R28", "pass")


OTHER_TITLES = [
    "[F04 3/6 mock] Count words",
    "[F04 4/6 tests] Count words",
    "[F04 5/6 impl] Count words",
    "[B12 A/B test] Crash",
    "[B12 B/B fix] Crash",
    "[F04 test-fix] Wrong date",
    "[v0.2 tests] End-to-end tests",
    "[refactor] Split",
    "[rules] Pin",
    "[docs] Notes",
    "[docs] Release v0.2",
    "[version] Raise the version to 0.2.0",
    "Raise the version to v0.2.0",
]


class OtherKindsTests(CheckTestCase):
    """(c) for every kind but ``version`` and the release, and titles of no kind."""

    @classmethod
    def setUpClass(cls):
        """Builds two PRs: one raising ``pyproject.toml``'s version, one adding a dependency."""
        base = {PYPROJECT: pyproject("0.1.0")}
        cls.raised = pr_sandbox({PYPROJECT: pyproject("0.2.0")}, base, PY_CONFIG)
        cls.addClassCleanup(cls.raised.close)
        cls.kept = pr_sandbox({PYPROJECT: pyproject("0.1.0", '"rich"')}, base, PY_CONFIG)
        cls.addClassCleanup(cls.kept.close)

    def test_every_other_title_that_changes_the_version_fails(self):
        """Each title changing the version fails R28 on ``pyproject.toml``."""
        for title, out in zip(OTHER_TITLES, parallel(self.raised.check_pr, OTHER_TITLES)):
            with self.subTest(title=title):
                self.assert_rule(out, "R28", "fail")
                self.assert_paths(out, "R28", [PYPROJECT])

    def test_every_other_title_that_keeps_the_version_passes(self):
        """Each title with the version kept passes R28."""
        for title, out in zip(OTHER_TITLES, parallel(self.kept.check_pr, OTHER_TITLES)):
            with self.subTest(title=title):
                self.assert_rule(out, "R28", "pass")


class MergeBaseConfigTests(PrefetchedCase):
    """The version files come from the merge base's config (contract 3)."""

    def test_entry_added_in_the_pr_is_not_used(self):
        """``VERSION`` holds 0.1.0 and ``pyproject.toml`` 0.2.0. A release PR for v0.2.0 that
        itself adds the ``VERSION`` entry to the config passes R28: the base's config has no
        such entry. With the entry already in the base's config, the release fails on
        ``VERSION``."""
        base = {PYPROJECT: pyproject("0.2.0"), VERSION_FILE: "0.1.0\n"}
        before = run_pr(release_title("v0.2.0"),
                        {**CHANGELOG, ".troy-mode/config.toml":
                         config("python", [(VERSION_FILE, PLAIN_PATTERN)])},
                        base_files=base, config=PY_CONFIG)
        after = release("v0.2.0", base, config("python", [(VERSION_FILE, PLAIN_PATTERN)]))
        self.assert_rule(before, "R28", "pass")
        self.assert_rule(after, "R28", "fail")
        self.assert_paths(after, "R28", [VERSION_FILE])


if __name__ == "__main__":
    unittest.main()
