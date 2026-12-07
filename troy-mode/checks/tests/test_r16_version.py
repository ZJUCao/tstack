"""Tests for R16's exception for the ``[version]`` PR (step S7 contract 5).

Written from the step S7 contract (section 5), tstack issue #149 (R16's Enforced by: "CI flags
every change to dependency files, except a ``[version]`` PR's change of the version line"), and
the plan after v0.2 (P1) before the code:

- In a ``[version]`` PR, a changed dependency file that is a version file and whose only change
  is its version line is not listed by R16. If that leaves no file, R16 passes.
- Every other changed dependency file is listed as before: one that is not a version file, a
  version file with any other change, and every dependency file in a PR of another kind.

Planted bugs of contract section 10 caught here:

- "R16 silent on every ``pyproject.toml`` change":
  ``VersionPrTests.test_dependency_added_beside_the_version_warns``,
  ``VersionPrTests.test_line_removed_beside_the_version_warns``,
  ``VersionPrTests.test_pyproject_that_is_no_version_file_warns``, and
  ``OtherKindTests.test_impl_changing_only_the_version_line_warns``.
- "``[version] files`` ignored by the checks" (here: the exception keyed on the build file
  only): ``VersionPrTests.test_entry_that_is_a_dependency_file_is_not_listed``.
- "the CMake version only read on one line" (here: a multi-line ``project()``'s version change
  still listed): ``VersionPrTests.test_cmake_version_line_only_passes``.

On ``origin/main`` (``fed3d27``) the tests of ``VersionPrTests`` fail: the ``[version]`` title
does not parse, R16 lists every changed dependency file, and configs with ``[version]`` stop
troy-check. Two tests pass there by design, because the contract keeps R16 as it was for other
kinds: ``OtherKindTests.test_impl_changing_only_the_version_line_warns`` and
``OtherKindTests.test_refactor_changing_only_the_cmake_version_warns``.
"""

import unittest

from prefetch import PrefetchedCase, run_pr
from version_helpers import (
    CMAKELISTS, CPP_CONFIG, PACKAGE_JSON, PACKAGE_PATTERN, PLAIN_PATTERN, PY_CONFIG, PY_PATHS,
    PYPROJECT, VERSION_FILE, config, multi_line, one_line, package_json, pyproject, raise_title,
)

V020 = raise_title("v0.2.0")
PY_BASE = {PYPROJECT: pyproject("0.1.0")}


class VersionPrTests(PrefetchedCase):
    """R16 in a ``[version]`` PR. Each test also checks that the title parsed as ``version``,
    so a warning that R16 gives today for every kind does not pass for the exception's tests."""

    def assert_version_title(self, out):
        """The report's title is of kind ``version``."""
        self.assertEqual(((out.report or {}).get("title") or {}).get("kind"), "version",
                         out.describe())

    def test_version_line_only_passes(self):
        """``pyproject.toml``'s version line raised, nothing else: R16 passes."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0")}, base_files=PY_BASE, config=PY_CONFIG)
        self.assert_rule(out, "R16", "pass")
        self.assertEqual(out.paths("R16"), [], out.describe())

    def test_cmake_version_line_only_passes(self):
        """``CMakeLists.txt``'s version line raised, on one line or in a multi-line
        ``project()``: R16 passes."""
        for label, base, head in (("one line", one_line("0.1.0"), one_line("0.2.0")),
                                  ("three lines", multi_line("0.1.0"), multi_line("0.2.0"))):
            with self.subTest(form=label):
                out = run_pr(V020, {CMAKELISTS: head}, base_files={CMAKELISTS: base},
                             config=CPP_CONFIG)
                self.assert_rule(out, "R16", "pass")

    def test_dependency_added_beside_the_version_warns(self):
        """The version raised and ``rich`` added: R16 warns on ``pyproject.toml``."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0", deps='"rich>=13"')},
                     base_files=PY_BASE, config=PY_CONFIG)
        self.assert_rule(out, "R16", "warn")
        self.assert_paths(out, "R16", [PYPROJECT])
        self.assert_version_title(out)

    def test_line_removed_beside_the_version_warns(self):
        """The version raised and ``requires-python`` removed: R16 warns on the file."""
        head = pyproject("0.2.0").replace('requires-python = ">=3.13"\n', "")
        out = run_pr(V020, {PYPROJECT: head}, base_files=PY_BASE, config=PY_CONFIG)
        self.assert_rule(out, "R16", "warn")
        self.assert_paths(out, "R16", [PYPROJECT])
        self.assert_version_title(out)

    def test_cmake_other_line_changed_warns(self):
        """The multi-line ``project()``'s ``LANGUAGES`` changed beside the version: warns."""
        out = run_pr(V020, {CMAKELISTS: multi_line("0.2.0", "CXX")},
                     base_files={CMAKELISTS: multi_line("0.1.0")}, config=CPP_CONFIG)
        self.assert_rule(out, "R16", "warn")
        self.assert_paths(out, "R16", [CMAKELISTS])
        self.assert_version_title(out)

    def test_other_dependency_file_is_listed_alone(self):
        """``environment.yml`` changed beside the version line: R16 lists it, not
        ``pyproject.toml``."""
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0"), "environment.yml": "name: wc\n"},
                     base_files=PY_BASE, config=PY_CONFIG)
        self.assert_rule(out, "R16", "warn")
        self.assert_paths(out, "R16", ["environment.yml"])
        self.assert_version_title(out)

    def test_entry_that_is_a_dependency_file_is_not_listed(self):
        """A ``[version] files`` entry ``web/package.json``, a dependency file here: its version
        line raised with ``pyproject.toml``'s, R16 passes."""
        paths = {**PY_PATHS, "dependencies": PY_PATHS["dependencies"] + ["**/package.json"]}
        cfg = config("python", [(PACKAGE_JSON, PACKAGE_PATTERN)], paths=paths)
        out = run_pr(V020, {PYPROJECT: pyproject("0.2.0"), PACKAGE_JSON: package_json("0.2.0")},
                     base_files={**PY_BASE, PACKAGE_JSON: package_json("0.1.0")}, config=cfg)
        self.assert_rule(out, "R16", "pass")

    def test_pyproject_that_is_no_version_file_warns(self):
        """No ``[lang]``, so ``pyproject.toml`` is a dependency file but no version file: its
        version line changed in a ``[version]`` PR is still listed."""
        cfg = config(None, [(VERSION_FILE, PLAIN_PATTERN)],
                     paths={"dependencies": ["pyproject.toml"]})
        out = run_pr(V020, {VERSION_FILE: "0.2.0\n", PYPROJECT: pyproject("0.2.0")},
                     base_files={VERSION_FILE: "0.1.0\n", **PY_BASE}, config=cfg)
        self.assert_rule(out, "R16", "warn")
        self.assert_paths(out, "R16", [PYPROJECT])
        self.assert_version_title(out)


class OtherKindTests(PrefetchedCase):
    """R16 in other kinds is as before (both pass on ``origin/main`` by design)."""

    def test_impl_changing_only_the_version_line_warns(self):
        """``[F04 5/6 impl]`` changing only ``pyproject.toml``'s version line: R16 warns on it."""
        out = run_pr("[F04 5/6 impl] Count words", {PYPROJECT: pyproject("0.2.0")},
                     base_files=PY_BASE, config=PY_CONFIG)
        self.assert_rule(out, "R16", "warn")
        self.assert_paths(out, "R16", [PYPROJECT])

    def test_refactor_changing_only_the_cmake_version_warns(self):
        """``[refactor]`` changing only ``CMakeLists.txt``'s version line: R16 warns on it."""
        out = run_pr("[refactor] Tidy CMake", {CMAKELISTS: one_line("0.2.0")},
                     base_files={CMAKELISTS: one_line("0.1.0")}, config=CPP_CONFIG)
        self.assert_rule(out, "R16", "warn")
        self.assert_paths(out, "R16", [CMAKELISTS])


if __name__ == "__main__":
    unittest.main()
