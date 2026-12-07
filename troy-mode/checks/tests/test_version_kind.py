"""Tests for the title kind ``[version] Raise the version to <tag>`` (step S7 contract 1).

Written from the step S7 contract (section 1), tstack issue #149 ("New PR kind ``version``
(R02 allows source and dependencies)"), and the plan after v0.2 (4.7) before the code:

- ``[version] Raise the version to vX.Y.Z`` parses with kind ``version``, the tag as its ID, no
  stage, and the summary; X, Y, Z are ``0`` or a number without a leading zero.
- Anything else that starts ``[version]`` matches no kind: the title is null and R02 fails.
- The text report's Kind line is ``Kind: version, version v0.2.0. May change: source,
  dependencies.``
- R02: the kind may change the ``source`` and ``dependencies`` classes only.

Planted bugs of contract section 10 caught here: none of the list is a title bug, but
"``v0.2.0`` compared with ``0.2.0``" needs the tag kept with its ``v`` as the ID:
``VersionTitleTests.test_titles_parse`` pins it, so the comparison has to strip it.

On ``origin/main`` (``fed3d27``) every test but one fails: no ``[version]`` title parses, so the
parsing, Kind line, and R02 tests fail (the R02 tests also assert that the title parsed).
``VersionTitleTests.test_malformed_titles_are_rejected`` passes there by design: today every
``[version]`` title is rejected; it guards the strictness of the new pattern.
"""

import unittest

from helpers import CheckTestCase, make_config, parallel, pr_sandbox
from prefetch import PrefetchedCase, run_pr
from version_helpers import PY_CONFIG, PYPROJECT, pyproject, raise_title

TITLE = raise_title("v0.2.0")
CONFIG = make_config(paths={"dependencies": ["requirements.txt"]})
# Every changed path mapped to its class (troy-check's built-in patterns plus CONFIG).
CLASSES = {
    "src/app.py": "source",
    "VERSION": "source",
    "src/wordcount/__init__.py": "source",
    "requirements.txt": "dependencies",
    "tests/test_a.py": "tests",
    "version-tests/test_v0_2.py": "tests",
    "docs/guide.md": "docs",
    "README.md": "docs",
    "CHANGELOG.md": "docs",
    ".troy-mode/a.txt": "config",
    ".github/workflows/x.yml": "config",
}
REJECTED = [
    "[version] Bump",
    "[version] Raise the version to 0.2.0",
    "[version] Raise the version to v0.2",
    "[version] Raise the version to v0.02.0",
    "[Version] Raise the version to v0.2.0",
    "[version]  Raise the version to v0.2.0",
    "[VERSION] Raise the version to v0.2.0",
    "[version] Raise the version to v01.2.0",
    "[version] Raise the version to v0.2.00",
    "[version] Raise the version to v0.2.0.1",
    "[version] Raise the version to V0.2.0",
    # Added after the planted bugs "a doubled v accepted" and "another verb accepted" survived.
    "[version] Raise the version to vv0.2.0",
    "[version] Set the version to v0.2.0",
    "[version] Raise the version to v0.2.0 now",
    "[version] raise the version to v0.2.0",
    "[version] Raise the version to",
    "[version]Raise the version to v0.2.0",
    "[version]",
    "[version v0.2.0] Raise the version to v0.2.0",
]


class VersionTitleTests(CheckTestCase):
    """The title parses with kind, tag, and summary; every other ``[version]`` title does not."""

    @classmethod
    def setUpClass(cls):
        """Builds one PR repository shared by all title cases."""
        cls.sb = pr_sandbox({"src/app.py": "x = 1\n"})
        cls.addClassCleanup(cls.sb.close)

    def parsed(self, title):
        """Runs ``pr`` on a title and returns the outcome."""
        out = self.sb.check_pr(title)
        self.assertIsNotNone(out.report, out.describe())
        return out

    def test_titles_parse(self):
        """Kind ``version``, the tag (with its ``v``) as the ID, stage null, and the summary,
        for a first tag, a patch, a major version, and numbers of several digits."""
        tags = ["v0.2.0", "v0.1.1", "v1.0.0", "v0.10.0", "v12.30.405"]
        outs = parallel(self.parsed, [raise_title(tag) for tag in tags])
        for tag, out in zip(tags, outs):
            with self.subTest(tag=tag):
                self.assertEqual(out.report["title"],
                                 {"kind": "version", "id": tag, "stage": None,
                                  "summary": f"Raise the version to {tag}"}, out.describe())

    def test_malformed_titles_are_rejected(self):
        """A bare summary, a tag without ``v`` or with two numbers, a leading zero, a wrong case,
        two spaces, extra words, or no summary: no kind, R02 fails, exit 1 (contract 1's list
        and titles that follow from its format)."""
        for title, out in zip(REJECTED, parallel(self.parsed, REJECTED)):
            with self.subTest(title=title):
                self.assertIsNone(out.report["title"], f"{title!r}\n" + out.describe())
                self.assert_rule(out, "R02", "fail")
                self.assert_exit(out, 1)

    def test_text_report_names_the_tag(self):
        """The text report's Kind line is ``Kind: version, version v0.2.0. May change: source,
        dependencies.``"""
        out = self.sb.check_pr(TITLE, json_report=False)
        kind = [line for line in out.stdout.splitlines() if line.startswith("Kind:")]
        self.assertEqual(kind, ["Kind: version, version v0.2.0. May change: source, "
                                "dependencies."], out.describe())


class VersionPathClassTests(CheckTestCase):
    """R02: a ``[version]`` PR may change the source and dependencies classes only."""

    @classmethod
    def setUpClass(cls):
        """Builds one PR that adds a file of each class."""
        cls.sb = pr_sandbox({path: "x\n" for path in CLASSES}, config=CONFIG)
        cls.addClassCleanup(cls.sb.close)

    def test_only_source_and_dependencies(self):
        """R02 fails exactly for the docs, tests, and config paths, and the title parsed."""
        out = self.sb.check_pr(TITLE)
        self.assertIsNotNone(out.report, out.describe())
        self.assertEqual((out.report["title"] or {}).get("kind"), "version", out.describe())
        self.assert_rule(out, "R02", "fail")
        expected = [p for p, c in CLASSES.items() if c not in ("source", "dependencies")]
        self.assertEqual(sorted(out.paths("R02")), sorted(expected), out.describe())


class VersionR02PassTests(PrefetchedCase):
    """R02 passes for a ``[version]`` PR that changes only source and dependency files."""

    def test_source_and_dependency_pass(self):
        """A version file in ``src/`` and a configured dependency file: R02 passes."""
        out = run_pr(TITLE, {"src/app.py": "x = 2\n", "requirements.txt": "pytest\n"},
                     base_files={"src/app.py": "x = 1\n"}, config=CONFIG)
        self.assert_rule(out, "R02", "pass")

    def test_pyproject_version_line_passes(self):
        """A Python project's ``pyproject.toml`` version line raised: R02 passes."""
        out = run_pr(TITLE, {PYPROJECT: pyproject("0.2.0")},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R02", "pass")

    def test_docs_path_fails(self):
        """A ``CHANGELOG.md`` beside the version line fails R02 on that path only."""
        out = run_pr(TITLE, {PYPROJECT: pyproject("0.2.0"), "CHANGELOG.md": "# Changes\n"},
                     base_files={PYPROJECT: pyproject("0.1.0")}, config=PY_CONFIG)
        self.assert_rule(out, "R02", "fail")
        self.assert_paths(out, "R02", ["CHANGELOG.md"])
        self.assertEqual((out.report.get("title") or {}).get("kind"), "version",
                         out.describe())


if __name__ == "__main__":
    unittest.main()
