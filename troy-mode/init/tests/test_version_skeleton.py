"""The language step writes a version file that R28 reads (step S7 contract 8).

Written from the step S7 contract (sections 3, 4, and 8), tstack issue #149 ("the cpp skeleton
gains ``VERSION 0.1.0``"), and the plan after v0.2 (4.7: "a new C/C++ project has a version
file") before the code:

- ``troy_init.py lang cpp`` in a project without ``CMakeLists.txt`` writes it with
  ``project(<name> VERSION 0.1.0 LANGUAGES C CXX)``, the name from ``--project-name`` or the
  folder; a project's own ``CMakeLists.txt`` is kept as it is.
- ``lang python`` still writes ``version = "0.1.0"`` in ``[project]`` (unchanged).
- So a new project's first release PR, ``[docs] Release v0.1.0``, passes the project's own R28,
  and one for another tag fails on the build file.

Planted bugs of contract section 10 caught here:

- "the skeleton without ``VERSION 0.1.0``":
  ``CppSkeletonTest.test_created_cmakelists_holds_version_0_1_0``,
  ``CppSkeletonTest.test_project_name_reaches_the_version_line``, and
  ``CppReleaseTest.test_release_of_v0_1_0_passes_r28``.

On ``origin/main`` (``fed3d27``) the C/C++ skeleton's line is ``project(<name> C CXX)`` and
troy-check has no R28, so the C/C++ tests and both release tests fail. Two tests pass there by
design, because the contract keeps that behavior: ``CppOwnFileTest.test_own_cmakelists_is_kept``
and ``PythonSkeletonTest.test_created_pyproject_holds_version_0_1_0``.
"""

import tomllib
import unittest

from init_helpers import (
    EMAIL, PROJECT, InitCase, Project, pr_body, results_by_rule, shared_plugin,
)
from lang_helpers import lang_done, lang_project, run_lang, shared_lang_project
from rules_helpers import nonblank_lines

OWN_CMAKELISTS = ("cmake_minimum_required(VERSION 3.28)\nproject(habit LANGUAGES CXX)\n"
                  "include(cmake/troy.cmake)\n\nadd_executable(habit src/main.cc)\n")
RELEASE_BODY = pr_body("Release the first version.", "The v0.1.0 section of the changelog.")


def code_lines(text: str) -> list:
    """The lines of a CMake file that are neither blank nor comments, stripped."""
    return [line.strip() for line in nonblank_lines(text) if not line.lstrip().startswith("#")]


def release_check(project: Project, tag: str):
    """Commits a release PR ``[docs] Release <tag>`` on top of HEAD and runs the project's
    troy-check on it, with HEAD before the commit as the base."""
    base = project.git("rev-parse", "HEAD").strip()
    title = f"[docs] Release {tag}"
    project.write("CHANGELOG.md", f"# Changelog\n\n## {tag}\n\nThe first version.\n")
    project.git("add", "--", "CHANGELOG.md")
    project.git("commit", "-q", "-m", title, email=EMAIL)
    out = project.troy_check(base, title, RELEASE_BODY)
    project.git("reset", "-q", "--hard", base)
    return out


class CppSkeletonTest(InitCase):
    """``lang cpp`` in a project with no ``CMakeLists.txt``."""

    @classmethod
    def setUpClass(cls):
        """Runs the C/C++ step once."""
        cls.plugin = shared_plugin(hooks=True)
        cls.project = lang_project(cls.plugin)
        cls.out = run_lang(cls.project, cls.plugin, "cpp")

    def test_created_cmakelists_holds_version_0_1_0(self):
        """The created file's lines are the minimum version, ``project(habit-tracker VERSION
        0.1.0 LANGUAGES C CXX)``, and the include, in that order."""
        self.report_of(self.out, 0)
        self.assertEqual(code_lines(self.project.read("CMakeLists.txt")),
                         ["cmake_minimum_required(VERSION 3.28)",
                          f"project({PROJECT} VERSION 0.1.0 LANGUAGES C CXX)",
                          "include(cmake/troy.cmake)"])

    def test_project_name_reaches_the_version_line(self):
        """``--project-name Voice``: the line is ``project(Voice VERSION 0.1.0 LANGUAGES C
        CXX)``."""
        project = shared_lang_project(self.plugin)
        self.report_of(run_lang(project, self.plugin, "cpp", "--project-name", "Voice"), 0)
        self.assertIn("project(Voice VERSION 0.1.0 LANGUAGES C CXX)",
                      code_lines(project.read("CMakeLists.txt")))


class CppOwnFileTest(InitCase):
    """``lang cpp`` in a project with its own ``CMakeLists.txt`` that has no ``VERSION``."""

    def test_own_cmakelists_is_kept(self):
        """The project's file, ``project(habit LANGUAGES CXX)``, is kept byte for byte: the
        step adds no ``VERSION``. Passes on ``origin/main`` by design."""
        plugin = shared_plugin(hooks=True)
        project = lang_project(plugin, base_files={"CMakeLists.txt": OWN_CMAKELISTS})
        report = self.report_of(run_lang(project, plugin, "cpp"), 0)
        self.assertEqual(self.actions_of(report)["CMakeLists.txt"], "keep")
        self.assertEqual(project.read_bytes("CMakeLists.txt"), OWN_CMAKELISTS.encode("utf-8"))


class PythonSkeletonTest(InitCase):
    """``lang python`` in a project with no ``pyproject.toml``."""

    def test_created_pyproject_holds_version_0_1_0(self):
        """``[project]`` has ``version = "0.1.0"``, written as one line ``version = "0.1.0"``.
        Passes on ``origin/main`` by design (contract 8: unchanged)."""
        plugin = shared_plugin(hooks=True)
        project = shared_lang_project(plugin)
        self.report_of(run_lang(project, plugin, "python"), 0)
        text = project.read("pyproject.toml")
        self.assertEqual(tomllib.loads(text)["project"]["version"], "0.1.0")
        self.assertIn('version = "0.1.0"', text.split("\n"))


class ReleaseChecks:
    """A new project after the language step: its first release PR against R28.

    Mixed into one TestCase per language; LANG names the pack and BUILD its build file.
    """

    LANG = "cpp"
    BUILD = "CMakeLists.txt"

    @classmethod
    def setUpClass(cls):
        """Sets up, runs and commits the language step, then checks two release PRs."""
        cls.plugin = shared_plugin(hooks=True)
        cls.project, _, _ = lang_done(cls.plugin, cls.LANG)
        cls.first = release_check(cls.project, "v0.1.0")
        cls.other = release_check(cls.project, "v0.2.0")

    def test_release_of_v0_1_0_passes_r28(self):
        """``[docs] Release v0.1.0``: the build file holds 0.1.0, so R28 passes."""
        results = results_by_rule(self.first)
        self.assertIn("R28", results, self.first.describe())
        self.assertEqual(results["R28"]["result"], "pass", results["R28"])

    def test_release_of_v0_2_0_fails_on_the_build_file(self):
        """``[docs] Release v0.2.0``: the build file holds 0.1.0, so R28 fails on it."""
        results = results_by_rule(self.other)
        self.assertIn("R28", results, self.other.describe())
        self.assertEqual(results["R28"]["result"], "fail", results["R28"])
        paths = [d.get("path") for d in results["R28"]["details"] if d.get("path")]
        self.assertEqual(paths, [self.BUILD], results["R28"])


class CppReleaseTest(ReleaseChecks, InitCase):
    """The C/C++ pack: ``CMakeLists.txt``'s ``project()`` holds ``VERSION 0.1.0``."""


class PythonReleaseTest(ReleaseChecks, InitCase):
    """The Python pack: ``pyproject.toml``'s ``[project]`` holds ``version = "0.1.0"``."""

    LANG = "python"
    BUILD = "pyproject.toml"


if __name__ == "__main__":
    unittest.main()
