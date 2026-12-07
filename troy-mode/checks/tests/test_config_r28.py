"""Tests for the config's ``[version] files`` table and its default (step S7 contract 2).

Written from the step S7 contract (section 2) and tstack issue #149 before the code:

- ``.troy-mode/config.toml`` may hold a ``[version]`` table with one key, ``files``: a list of
  tables, each with exactly ``path`` (a string, not empty) and ``pattern`` (a valid Python
  regular expression with a named group ``version``, a string, not empty). ``files = []`` and
  no ``[version]`` table are valid.
- Every other shape is a config error: exit 2 and standard error starting with
  ``troy-check: error:``, for ``pr`` and ``code`` (config from the merge base) and ``commit``
  (config from the working tree).
- ``troy-mode/checks/config.default.toml`` has ``[version]`` with ``files = []`` and comments
  naming ``pyproject.toml``, ``CMakeLists.txt``, ``VERSION``, R28, and an example with
  ``(?P<version>``; troy-check accepts the default config as it is.

Planted bugs of contract section 10 caught here:

- "the default config without ``[version]``":
  ``DefaultConfigTests.test_default_has_an_empty_version_table`` and
  ``DefaultConfigTests.test_comments_name_the_version_files_r28_and_an_example``.
- "``[version] files`` ignored by the checks" (in its config form: the table refused, or a bad
  entry let through): ``ValidTablesTests`` and ``RefusedTablesTests``.

On ``origin/main`` (``fed3d27``) troy-check refuses every ``[version]`` table as an unknown
section. So the valid-table tests and the default-config tests fail there. The refused-table
tests would pass on today's blanket refusal, so they also assert that the error is not
"unknown section [version]", which makes them fail there. One test passes there by design:
``DefaultConfigTests.test_troy_check_accepts_the_default_config`` (the default config parses
today; it guards that the new table keeps it valid).
"""

import tomllib
import unittest
from pathlib import Path

from code_helpers import run_code
from helpers import EMAIL, CheckTestCase, Sandbox, make_config, parallel
from prefetch import PrefetchedCase, run_pr
from version_helpers import INIT_PATTERN, PLAIN_PATTERN

CHECKS = Path(__file__).resolve().parents[1]
DEFAULT = CHECKS / "config.default.toml"
TITLE = "[docs] Notes"
DOCS_CHANGE = {"docs/a.md": "a\n"}
OLD_REFUSAL = "unknown section [version]"
INIT_ENTRY = "{ path = \"src/wordcount/__init__.py\", pattern = '%s' }" % INIT_PATTERN
PLAIN_ENTRY = "{ path = \"VERSION\", pattern = '%s' }" % PLAIN_PATTERN

# Tables placed after [identity]; a top-level key must come first, so those are prefixes.
VALID = {
    "empty files": "[version]\nfiles = []\n",
    "one entry": "[version]\nfiles = [%s]\n" % INIT_ENTRY,
    "two entries": "[version]\nfiles = [%s, %s]\n" % (INIT_ENTRY, PLAIN_ENTRY),
    "entries over several lines": "[version]\nfiles = [\n  %s,\n  %s,\n]\n" % (INIT_ENTRY,
                                                                          PLAIN_ENTRY),
    "array of tables": ("[[version.files]]\npath = \"VERSION\"\npattern = '%s'\n"
                        % PLAIN_PATTERN),
    "basic string pattern": ('[version]\nfiles = [{ path = "VERSION", '
                             'pattern = "^(?P<version>[0-9]+\\\\.[0-9]+\\\\.[0-9]+)$" }]\n'),
}
BAD_TABLE = {
    "version a string": 'version = "VERSION"\n',
    "version a number": "version = 3\n",
    "version a list": 'version = ["VERSION"]\n',
}
INVALID = {
    "unknown key beside files": "[version]\nfiles = []\nother = 1\n",
    "files misspelled": "[version]\nfile = []\n",
    "files a string": '[version]\nfiles = "VERSION"\n',
    "files a table": "[version]\nfiles = %s\n" % PLAIN_ENTRY,
    "files a number": "[version]\nfiles = 1\n",
    "entry a string": '[version]\nfiles = ["VERSION"]\n',
    "entry a number": "[version]\nfiles = [1]\n",
    "entry a list": '[version]\nfiles = [["VERSION", "x"]]\n',
    "entry with an unknown key": ("[version]\nfiles = [{ path = \"VERSION\", pattern = '%s', "
                                  'flags = "i" }]\n' % PLAIN_PATTERN),
    "entry without path": "[version]\nfiles = [{ pattern = '%s' }]\n" % PLAIN_PATTERN,
    "entry without pattern": '[version]\nfiles = [{ path = "VERSION" }]\n',
    "empty entry": "[version]\nfiles = [{}]\n",
    "path a number": "[version]\nfiles = [{ path = 1, pattern = '%s' }]\n" % PLAIN_PATTERN,
    "path a list": ("[version]\nfiles = [{ path = [\"VERSION\"], pattern = '%s' }]\n"
                    % PLAIN_PATTERN),
    "path empty": "[version]\nfiles = [{ path = \"\", pattern = '%s' }]\n" % PLAIN_PATTERN,
    "pattern a number": '[version]\nfiles = [{ path = "VERSION", pattern = 1 }]\n',
    "pattern empty": '[version]\nfiles = [{ path = "VERSION", pattern = "" }]\n',
    "pattern not a regular expression": ("[version]\nfiles = [{ path = \"VERSION\", "
                                         "pattern = '(?P<version>[0-9' }]\n"),
    "pattern with no group": ("[version]\nfiles = [{ path = \"VERSION\", "
                              "pattern = '^[0-9]+\\.[0-9]+\\.[0-9]+$' }]\n"),
    "pattern with an unnamed group": ("[version]\nfiles = [{ path = \"VERSION\", "
                                      "pattern = '^([0-9]+\\.[0-9]+\\.[0-9]+)$' }]\n"),
    "pattern with another group name": ("[version]\nfiles = [{ path = \"VERSION\", "
                                        "pattern = '^(?P<ver>[0-9]+\\.[0-9]+\\.[0-9]+)$' }]\n"),
    "a good entry then a bad one": ("[version]\nfiles = [%s, { path = \"VERSION\" }]\n"
                                    % INIT_ENTRY),
}


def config_of(text: str) -> str:
    """A full config: identity, then the tables of ``text``."""
    return make_config(extra=text)


def prefixed(text: str) -> str:
    """A full config whose first line is the top-level key of ``text``, then identity."""
    return text + "\n" + make_config()


def all_invalid() -> dict:
    """Every refused config's full text by label."""
    found = {label: config_of(text) for label, text in INVALID.items()}
    found.update({label: prefixed(text) for label, text in BAD_TABLE.items()})
    return found


def commit_outcome(text: str):
    """Runs ``troy_check.py commit`` in a repository whose working tree holds the config."""
    with Sandbox(config=text) as sandbox:
        return sandbox.check_commit(message="Fix the docs", email=EMAIL)


class ValidTablesTests(PrefetchedCase):
    """``files = []``, entries, and the array-of-tables form are accepted everywhere."""

    def test_pr_accepts_every_valid_table(self):
        """``pr`` on a docs PR runs cleanly with each valid table (exit 0)."""
        for label, text in VALID.items():
            with self.subTest(config=label):
                self.assert_clean(run_pr(TITLE, DOCS_CHANGE, config=config_of(text)))

    def test_code_accepts_every_valid_table(self):
        """``code`` runs cleanly with each valid table (exit 0)."""
        for label, text in VALID.items():
            with self.subTest(config=label):
                self.assert_clean(run_code(TITLE, config=config_of(text)))


class CommitValidTablesTests(CheckTestCase):
    """``commit`` reads the working tree's config with the same rules."""

    def test_commit_accepts_every_valid_table(self):
        """Each valid table: ``commit`` exits 0."""
        texts = [config_of(text) for text in VALID.values()]
        for label, out in zip(VALID, parallel(commit_outcome, texts)):
            with self.subTest(config=label):
                self.assert_exit(out, 0)


class RefusedTablesTests(PrefetchedCase):
    """Each wrong shape of ``[version]`` is a config error for ``pr`` and ``code``."""

    def assert_config_error(self, out):
        """Exit 2, standard error starting ``troy-check: error:``, and not the old refusal of
        the whole table."""
        self.assert_exit(out, 2)
        self.assertTrue(out.stderr.startswith("troy-check: error:"), out.describe())
        self.assertNotIn(OLD_REFUSAL, out.stderr, out.describe())

    def test_pr_refuses_every_invalid_table(self):
        """``pr`` stops on each invalid table, the config read from the merge base."""
        for label, text in all_invalid().items():
            with self.subTest(config=label):
                self.assert_config_error(run_pr(TITLE, DOCS_CHANGE, config=text))

    def test_code_refuses_every_invalid_table(self):
        """``code`` stops on each invalid table."""
        for label, text in all_invalid().items():
            with self.subTest(config=label):
                self.assert_config_error(run_code(TITLE, config=text))


class CommitRefusedTablesTests(CheckTestCase):
    """``commit`` stops on each invalid table of the working tree's config."""

    def test_commit_refuses_every_invalid_table(self):
        """Exit 2, ``troy-check: error:`` first on standard error, not the old refusal."""
        cases = all_invalid()
        for label, out in zip(cases, parallel(commit_outcome, list(cases.values()))):
            with self.subTest(config=label):
                self.assert_exit(out, 2)
                self.assertTrue(out.stderr.startswith("troy-check: error:"), out.describe())
                self.assertNotIn(OLD_REFUSAL, out.stderr, out.describe())


def comment_block(lines: list, header: int) -> list:
    """The comment lines of a table: those right above its header and those after it, up to
    the next table header."""
    above = []
    index = header - 1
    while index >= 0 and lines[index].lstrip().startswith("#"):
        above.insert(0, lines[index])
        index -= 1
    below = []
    for line in lines[header + 1:]:
        if line.startswith("["):
            break
        if line.lstrip().startswith("#"):
            below.append(line)
    return above + below


class DefaultConfigTests(CheckTestCase):
    """``config.default.toml``'s ``[version]`` table (contract 2)."""

    @classmethod
    def setUpClass(cls):
        """Reads the default config."""
        cls.text = DEFAULT.read_bytes().decode("utf-8")
        cls.lines = cls.text.replace("\r\n", "\n").split("\n")

    def test_default_has_an_empty_version_table(self):
        """The file parses as TOML and its ``[version]`` table is exactly ``files = []``."""
        data = tomllib.loads(self.text)
        self.assertEqual(data.get("version"), {"files": []})

    def test_comments_name_the_version_files_r28_and_an_example(self):
        """The ``[version]`` table's comments name ``pyproject.toml`` and ``[project]``,
        ``CMakeLists.txt``, ``project()`` and ``VERSION``, R28, and an example entry with
        ``(?P<version>``."""
        headers = [i for i, line in enumerate(self.lines) if line.strip() == "[version]"]
        self.assertEqual(len(headers), 1, "config.default.toml has no single [version] header")
        block = "\n".join(comment_block(self.lines, headers[0]))
        for word in ("pyproject.toml", "[project]", "CMakeLists.txt", "project(", "VERSION",
                     "R28", "(?P<version>", "path", "pattern"):
            with self.subTest(word=word):
                self.assertIn(word, block)

    def test_troy_check_accepts_the_default_config(self):
        """With the default config as the project's config, ``pr``, ``code``, and ``commit``
        run without a config error (exit 0 on a docs PR). Passes on ``origin/main`` by design."""
        outs = [run_pr(TITLE, DOCS_CHANGE, config=self.text),
                run_code(TITLE, config=self.text), commit_outcome(self.text)]
        for name, out in zip(("pr", "code", "commit"), outs):
            with self.subTest(command=name):
                self.assert_exit(out, 0)


if __name__ == "__main__":
    unittest.main()
