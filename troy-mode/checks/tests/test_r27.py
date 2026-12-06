"""R27: a bug's test PR proven against a model fix (tstack #148; plan after v0.2, 4.6).

Written from the step S6 contract (contracts 1, 2, and 3), tstack issue #148 (the rule's text
and its "How", option A), and the plan after v0.2 (section 4.6, the S6 row of section 5.2, and
P1's R27 row) before the code exists. The issue's file list says ``test_r25.py``: R25 was the
provisional ID, and the rule is R27 (plan D299).

- Contract 1, ``troycheck/modelfix.py``: ``extract`` finds the one ```` ```diff ```` block of
  the description's ``## Model fix`` section, and ``changed_paths`` lists every path the patch
  changes and refuses paths outside the repository. Unit tests: ``ExtractTests`` and
  ``ChangedPathsTests`` import the module from this plugin's ``troy-mode/checks``.
- Contract 2, ``troy_check.py model-fix``: writes the patch from the description, LF only,
  refuses a path that a fix PR may not change (tests, docs, and config, ``.troy-mode/**`` and
  ``.github/**`` included) by the config at the merge base, and removes a stale ``--out`` on
  every refusal. Black-box: the command runs as a subprocess on a throwaway repository, as
  every other troy-check test runs it (``ModelFixCommandTests``, ``ModelFixRefusalTests``,
  ``ModelFixUsageTests``), and once through ``troycheck.cli.main`` (``ModelFixMainTests``).
- Contract 3, ``troy-check code --model-fix --model-junit``: the result R27 after R11, SKIP off
  a bug's test PR, FAIL for each case the contract lists, PASS otherwise; R09 unchanged
  (``R27SkipTests``, ``R27PatchTests``, ``R27RunTests``, ``R27MustPassTests``,
  ``R27PlaceTests``).

Planted bugs of plan 5.2 (row S6) caught here:

- "a path outside source accepted": ``ModelFixRefusalTests.test_refused_classes`` (tests, docs,
  config, ``.troy-mode/**``, ``.github/**``, and a config pattern), ``test_mixed_patch_is_
  refused``, and ``R27PatchTests.test_refused_path_fails``.
- "``--model-junit`` passing with no run": ``R27RunTests.test_no_model_junit_fails``, and
  ``test_unreadable_model_report_fails`` and ``test_no_test_of_the_bug_fails`` (a run that
  holds nothing of the bug).

On ``origin/main`` (``b498ad4``) every test fails: ``troycheck.modelfix`` does not exist,
``model-fix`` is not a subcommand (argparse exits 2), and ``code`` refuses the two new options
with exit 2, so no report holds R27. Only the five tests of ``ModelFixUsageTests`` pass there,
by design: each expects exit 2, and argparse already exits 2 on the unknown subcommand.

Run from the repository root:
python -m unittest discover -s troy-mode/checks/tests -p test_r27.py -v
"""

from __future__ import annotations

import atexit
import contextlib
import hashlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path

from code_helpers import check_code, code_sandbox, run_code
from helpers import (
    CheckTestCase, Sandbox, base_env, make_config, parallel, run_checker, write_file,
)
from prefetch import PrefetchedCase
from reports import ERROR, FAIL, PASS, SKIP, junit, tests

CHECKS = Path(__file__).resolve().parents[1]
BUG_TEST = "[B12 A/B test] Crash on empty history"
SECTION = "## Model fix"
NO_MODEL_FIX = "No model fix"
PREFIX = "troy-check model-fix: "
# The bug's test PR adds a test file only (R02 for a test PR).
TEST_CHANGES = {"tests/test_b12_crash.py": "def test_b12_crash():\n    assert False\n"}
BASE_FILES = {
    "src/app.py": "VALUE = 1\n",
    "src/util.py": "HELPER = 1\n",
    "tests/test_app.py": "def test_f01_t01_value():\n    assert True\n",
    "spec/check_value.py": "CHECK = 1\n",
    "docs/guide.md": "# Guide\n",
    "README.md": "# App\n",
    "pyproject.toml": '[project]\nname = "app"\n',
}
# pyproject.toml is a dependency file, spec/** holds tests (contract 2: "as the pack config").
CONFIG = make_config(paths={"dependencies": ["pyproject.toml"], "tests": ["spec/**"]})
B12 = ("test_b12_empty_history", "test_b12_other")


# ------------------------------------------------------------------ patches

def modify(path: str, old: str = "VALUE = 1", new: str = "VALUE = 2") -> str:
    """A ``git diff`` of a one-line change of an existing file."""
    return (f"diff --git a/{path} b/{path}\n"
            "index 1111111..2222222 100644\n"
            f"--- a/{path}\n+++ b/{path}\n"
            f"@@ -1 +1 @@\n-{old}\n+{new}\n")


def add(path: str, line: str = "NEW = 1") -> str:
    """A ``git diff`` that adds a one-line file."""
    return (f"diff --git a/{path} b/{path}\n"
            "new file mode 100644\n"
            "index 0000000..3333333\n"
            f"--- /dev/null\n+++ b/{path}\n"
            f"@@ -0,0 +1 @@\n+{line}\n")


def delete(path: str, line: str = "HELPER = 1") -> str:
    """A ``git diff`` that deletes a one-line file."""
    return (f"diff --git a/{path} b/{path}\n"
            "deleted file mode 100644\n"
            "index 4444444..0000000\n"
            f"--- a/{path}\n+++ /dev/null\n"
            f"@@ -1 +0,0 @@\n-{line}\n")


def rename(old: str, new: str, word: str = "rename") -> str:
    """A ``git diff`` of a pure rename (or, with ``word="copy"``, a copy)."""
    return (f"diff --git a/{old} b/{new}\n"
            "similarity index 100%\n"
            f"{word} from {old}\n{word} to {new}\n")


SRC_PATCH = modify("src/app.py")
DEP_PATCH = modify("pyproject.toml", '[project]', '[project]  # fixed')


def body_with(patch: str | None, before: str = "", after: str = "## Soft-limit reason\n\nNone\n",
              note: str = "The fix that the tests ran with.\n\n") -> str:
    """A PR description with a ``## Model fix`` section holding one ```diff block.

    Args:
        patch: The block's text, ending with a line feed; None for a section without a block.
        before: Text placed before the usual sections.
        after: Sections after ``## Model fix``.
        note: Text of the section before the block.

    Returns:
        The description.
    """
    block = "" if patch is None else "```diff\n" + patch + "```\n\n"
    return (before + "## Why\n\nB12 crashes on an empty history.\n\n## What\n\nA reproduction "
            "test.\n\n## Checks\n\nThe tests ran.\n\n" + SECTION + "\n\n" + note + block + after)


# ------------------------------------------------------------------ files outside the sandboxes

_FILES = tempfile.TemporaryDirectory(prefix="troycheck-r27-")
atexit.register(_FILES.cleanup)
FILES = Path(_FILES.name)
MISSING = str(FILES / "no-such-model-junit.xml")


def put(text: str, suffix: str) -> str:
    """Writes a file named after its content's hash, so equal content gives an equal path.

    The prefetch pass and the real pass then pass the same argument, and the cached outcome
    of the first is found by the second.

    Args:
        text: The file's text, written as UTF-8 with LF line endings.
        suffix: The file's extension, such as ``.xml``.

    Returns:
        The file's absolute path.
    """
    path = FILES / (hashlib.sha1(text.encode("utf-8")).hexdigest()[:16] + suffix)
    if not path.exists():
        write_file(FILES, path.name, text)
    return str(path)


def model_report(*groups) -> str:
    """A JUnit report of the run with the model fix, from ``tests(status, *names)`` lists."""
    return junit([case for group in groups for case in group])


GOOD_MODEL = model_report(tests(PASS, *B12), tests(PASS, "test_f01_t01_value"))


# ------------------------------------------------------------------ module access

def modelfix():
    """Imports ``troycheck.modelfix`` from this plugin's ``troy-mode/checks``.

    Raises:
        AssertionError: The module cannot be imported (it does not exist yet).
    """
    sys.path.insert(0, str(CHECKS))
    try:
        import troycheck.modelfix as module  # noqa: PLC0415
    except ImportError as exc:
        raise AssertionError(f"troycheck.modelfix cannot be imported: {exc}") from exc
    finally:
        sys.path.remove(str(CHECKS))
    return module


def cli_module():
    """Imports ``troycheck.cli`` from this plugin's ``troy-mode/checks``."""
    sys.path.insert(0, str(CHECKS))
    try:
        import troycheck.cli as module  # noqa: PLC0415
    finally:
        sys.path.remove(str(CHECKS))
    return module


def naming(outcome, rule: str, text: str) -> list:
    """The details of a rule whose path is ``text`` or whose message holds it."""
    return [d for d in outcome.details(rule)
            if d.get("path") == text or text in (d.get("message") or "")]


# ------------------------------------------------------------------ contract 1: extract

class ExtractTests(unittest.TestCase):
    """``extract(body)``: the patch of the ``## Model fix`` section (step S6 contract 1)."""

    def setUp(self):
        """Imports the module for each test, so each test fails alone while it is missing."""
        self.mod = modelfix()

    def test_section_constant(self):
        """``SECTION`` is the heading ``## Model fix``, and ``PatchError`` is an Exception."""
        self.assertEqual(self.mod.SECTION, SECTION)
        self.assertTrue(issubclass(self.mod.PatchError, Exception))

    def test_block_lines_joined_with_lf(self):
        """The block's lines between the fences, joined with LF, ending with one LF; a context
        line that is one space keeps its space."""
        patch = modify("src/app.py").replace("@@ -1 +1 @@\n", "@@ -1,2 +1,2 @@\n \n")
        found = self.mod.extract(body_with(patch))
        self.assertEqual(found, patch)
        self.assertTrue(found.endswith("\n") and not found.endswith("\n\n"), repr(found))

    def test_crlf_body_gives_lf(self):
        """A description with CRLF line endings gives the same patch with LF only."""
        found = self.mod.extract(body_with(SRC_PATCH).replace("\n", "\r\n"))
        self.assertEqual(found, SRC_PATCH)

    def test_trailing_spaces_on_heading_and_fences(self):
        """``## Model fix``, ```` ```diff ````, and ```` ``` ```` may end with spaces."""
        body = ("## Why\n\nx\n\n## Model fix   \n\n```diff  \n" + SRC_PATCH + "```   \n\n"
                "## Soft-limit reason\n\nNone\n")
        self.assertEqual(self.mod.extract(body), SRC_PATCH)

    def test_section_at_the_end_of_the_body(self):
        """The section may be the last one, its block closing on the last line."""
        body = "## Why\n\nx\n\n## Model fix\n\n```diff\n" + SRC_PATCH + "```"
        self.assertEqual(self.mod.extract(body), SRC_PATCH)

    def test_none_cases(self):
        """None for no body, no section, a section without a ```diff block, a heading that is
        not exactly ``## Model fix``, and a ```diff block only in another section."""
        cases = {
            "no body": None,
            "no section": "## Why\n\nx\n\n## What\n\ny\n",
            "section without a block": body_with(None),
            "a ```patch block": body_with(None, note="```patch\n" + SRC_PATCH + "```\n\n"),
            "a bare ``` block": body_with(None, note="```\n" + SRC_PATCH + "```\n\n"),
            "a level-3 heading": "## Why\n\nx\n\n### Model fix\n\n```diff\n" + SRC_PATCH
                                 + "```\n",
            "another heading": "## Why\n\nx\n\n## Model fixes\n\n```diff\n" + SRC_PATCH
                               + "```\n",
            "the block in a later section": body_with(
                None, after="## Soft-limit reason\n\n```diff\n" + SRC_PATCH + "```\n"),
            "the block in an earlier section": "## What\n\n```diff\n" + SRC_PATCH + "```\n\n"
                                               "## Model fix\n\nNone yet.\n",
        }
        for name, body in cases.items():
            with self.subTest(case=name):
                self.assertIsNone(self.mod.extract(body))

    def test_text_outside_the_block_is_allowed(self):
        """A sentence before the block and one after it, in the section, change nothing."""
        body = body_with(SRC_PATCH, note="Applied with `git apply`; see the triage.\n\n",
                         after="Rerun each round.\n\n## Soft-limit reason\n\nNone\n")
        self.assertEqual(self.mod.extract(body), SRC_PATCH)

    def test_block_in_another_section_is_ignored(self):
        """A ```diff block in ``## What`` does not count; the section's own block is returned."""
        other = modify("src/util.py", "HELPER = 1", "HELPER = 2")
        body = ("## Why\n\nx\n\n## What\n\n```diff\n" + other + "```\n\n## Model fix\n\n"
                "```diff\n" + SRC_PATCH + "```\n")
        self.assertEqual(self.mod.extract(body), SRC_PATCH)

    def test_errors(self):
        """PatchError for two ```diff blocks in the section, an empty block, a block of blank
        lines, and a block that is not closed (at the next section or at the end)."""
        cases = {
            "two blocks": body_with(SRC_PATCH, after="```diff\n" + DEP_PATCH + "```\n\n"
                                                     "## Soft-limit reason\n\nNone\n"),
            "an empty block": body_with("", note=""),
            "blank lines only": body_with("\n\n  \n"),
            "not closed before the next section": ("## Model fix\n\n```diff\n" + SRC_PATCH
                                                   + "\n## Soft-limit reason\n\nNone\n"),
            "not closed at the end": "## Model fix\n\n```diff\n" + SRC_PATCH,
        }
        for name, body in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(self.mod.PatchError):
                    self.mod.extract(body)


# ------------------------------------------------------------------ contract 1: changed_paths

class ChangedPathsTests(unittest.TestCase):
    """``changed_paths(patch)``: every path the patch changes, checked (step S6 contract 1)."""

    def setUp(self):
        """Imports the module for each test, so each test fails alone while it is missing."""
        self.mod = modelfix()

    def test_paths(self):
        """Paths from ``diff --git``, ``---``/``+++``, and rename and copy lines, both sides, in
        order of first appearance, without duplicates and without ``/dev/null``."""
        cases = {
            "one change": (SRC_PATCH, ["src/app.py"]),
            "two files in order": (modify("src/util.py", "HELPER = 1", "HELPER = 2") + SRC_PATCH,
                                   ["src/util.py", "src/app.py"]),
            "a new file": (add("src/new.py"), ["src/new.py"]),
            "a deleted file": (delete("src/util.py"), ["src/util.py"]),
            "a rename": (rename("src/a.py", "src/b.py"), ["src/a.py", "src/b.py"]),
            "a copy": (rename("src/a.py", "src/c.py", "copy"), ["src/a.py", "src/c.py"]),
            "a mode change": ("diff --git a/run.sh b/run.sh\nold mode 100644\nnew mode 100755\n",
                              ["run.sh"]),
            "--- and +++ only": ("--- a/src/app.py\n+++ b/src/app.py\n@@ -1 +1 @@\n-VALUE = 1\n"
                                 "+VALUE = 2\n", ["src/app.py"]),
            "the same file twice": (SRC_PATCH + SRC_PATCH, ["src/app.py"]),
            "dots inside a name": (modify("src/a..b.py"), ["src/a..b.py"]),
            "names that only start like .git": (modify(".gitignore") + modify(".github/x.yml"),
                                                [".gitignore", ".github/x.yml"]),
        }
        for name, (patch, want) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(self.mod.changed_paths(patch), want)

    def test_errors(self):
        """PatchError for an absolute path, a drive, a ``..`` part, a backslash, a path in
        ``.git/``, and a patch that changes no file."""
        cases = {
            "absolute in every line": modify("/etc/app.py"),
            "absolute rename target": rename("src/a.py", "/etc/a.py"),
            "a drive": modify("C:/app.py"),
            "a drive in a rename": rename("src/a.py", "C:/a.py"),
            "a .. part": modify("../outside.py"),
            "a .. part inside": modify("src/../../outside.py"),
            "a backslash": modify("src\\app.py"),
            "in .git": modify(".git/hooks/pre-commit"),
            "in .git, copied": rename("src/a.py", ".git/config", "copy"),
            "no file": "@@ -1 +1 @@\n-VALUE = 1\n+VALUE = 2\n",
            "only text": "The fix: set VALUE to 2.\n",
        }
        for name, patch in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(self.mod.PatchError):
                    self.mod.changed_paths(patch)

    def test_unprefixed_absolute_names(self):
        """PatchError for an absolute path or a drive that a ``---``/``+++`` line names with no
        ``a/`` or ``b/`` prefix, as ``diff -u`` writes it: stripping the first part would
        turn ``/etc/app.py`` into ``etc/app.py`` and ``C:/app.py`` into ``app.py``. Added
        after the planted bug "absolute path accepted" went uncaught by ``test_errors``,
        whose absolute paths all carry a prefix."""
        hunk = "@@ -1 +1 @@\n-VALUE = 1\n+VALUE = 2\n"
        cases = {
            "absolute": f"--- /etc/app.py\n+++ /etc/app.py\n{hunk}",
            "a drive": f"--- C:/app.py\n+++ C:/app.py\n{hunk}",
        }
        for name, patch in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(self.mod.PatchError):
                    self.mod.changed_paths(patch)


# ------------------------------------------------------------------ contract 2: model-fix

class ModelFixCase(CheckTestCase):
    """A bug's test PR on ``feature`` for the ``model-fix`` runs. It has no tests of its own."""

    @classmethod
    def setUpClass(cls):
        """Builds one repository: the base files and config on main, PR A on feature."""
        cls.sb = Sandbox(BASE_FILES, CONFIG)
        cls.addClassCleanup(cls.sb.close)
        cls.sb.branch()
        cls.sb.commit(TEST_CHANGES, message=BUG_TEST)
        cls.count = 0

    def out_path(self, *parts: str) -> Path:
        """A new ``--out`` path in the sandbox's temp folder, outside the repository."""
        type(self).count += 1
        return self.sb.tmp.joinpath(f"out{self.count}", *(parts or ("model-fix.patch",)))

    def body_file(self, body) -> Path:
        """Writes a description file (text, or raw bytes) outside the repository."""
        type(self).count += 1
        path = self.sb.tmp / f"body{self.count}.md"
        if isinstance(body, bytes):
            path.write_bytes(body)
        else:
            write_file(self.sb.tmp, path.name, body)
        return path

    def model_fix(self, body, out: Path, head: str | None = "feature", base: str = "main",
                  repo: bool = True, cwd: Path | None = None, stale: bool = False):
        """Runs ``troy_check.py model-fix``.

        Args:
            body: The description (text or bytes), written to the ``--body-file``.
            out: The ``--out`` path.
            head: The ``--head`` value, or None to leave it out.
            base: The ``--base`` value.
            repo: Whether to pass ``--repo``.
            cwd: The working folder; default the sandbox's temp folder.
            stale: Whether to write an older file at ``--out`` first.

        Returns:
            The outcome.
        """
        if stale:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(b"stale patch\n")
        args = ["model-fix", "--base", base, "--body-file", str(self.body_file(body)),
                "--out", str(out)]
        args += ["--head", head] if head else []
        args += ["--repo", str(self.sb.root)] if repo else []
        return self.sb.run_checker(*args, cwd=cwd)

    def assert_written(self, outcome, out: Path, patch: str, paths) -> None:
        """Exit 0, the patch at ``--out`` with LF only, and one stdout line naming the file and
        each changed path."""
        self.assert_exit(outcome, 0)
        self.assertTrue(out.is_file(), outcome.describe())
        data = out.read_bytes()
        self.assertNotIn(b"\r", data)
        self.assertEqual(data.decode("utf-8"), patch)
        lines = [line for line in outcome.stdout.splitlines() if line.strip()]
        self.assertEqual(len(lines), 1, outcome.describe())
        self.assertIn(out.name, lines[0])
        for path in paths:
            self.assertIn(path, lines[0])

    def assert_refused(self, outcome, out: Path) -> None:
        """Exit 1, nothing at ``--out``, and a reason on stderr that starts as the contract
        says."""
        self.assert_exit(outcome, 1)
        self.assertFalse(out.exists(), outcome.describe())
        self.assertTrue(outcome.stderr.startswith(PREFIX), outcome.describe())


class ModelFixCommandTests(ModelFixCase):
    """``model-fix`` writes the patch from the description (step S6 contract 2)."""

    def test_writes_the_patch(self):
        """A source change: exit 0, the patch at ``--out``, one line naming it and the path."""
        out = self.out_path()
        self.assert_written(self.model_fix(body_with(SRC_PATCH), out), out, SRC_PATCH,
                            ["src/app.py"])

    def test_crlf_description_gives_an_lf_patch(self):
        """A description with CRLF line endings: the patch is written with LF."""
        out = self.out_path()
        outcome = self.model_fix(body_with(SRC_PATCH).replace("\n", "\r\n"), out)
        self.assert_written(outcome, out, SRC_PATCH, ["src/app.py"])

    def test_creates_parent_folders(self):
        """``--out`` in folders that do not exist yet: they are made."""
        out = self.out_path("reports", "deep", "model-fix.patch")
        self.assert_written(self.model_fix(body_with(SRC_PATCH), out), out, SRC_PATCH,
                            ["src/app.py"])

    def test_replaces_an_older_file(self):
        """An older file at ``--out`` is replaced by the patch."""
        out = self.out_path()
        outcome = self.model_fix(body_with(SRC_PATCH), out, stale=True)
        self.assert_written(outcome, out, SRC_PATCH, ["src/app.py"])

    def test_dependency_and_source_paths_are_allowed(self):
        """A dependency file of the config (pyproject.toml), a new source file, a deleted one,
        and a rename inside source: each allowed, as for a fix PR."""
        patch = DEP_PATCH + add("src/new.py") + delete("src/util.py")
        out = self.out_path()
        self.assert_written(self.model_fix(body_with(patch), out), out, patch,
                            ["pyproject.toml", "src/new.py", "src/util.py"])
        patch = rename("src/app.py", "src/main.py")
        out = self.out_path()
        self.assert_written(self.model_fix(body_with(patch), out), out, patch,
                            ["src/app.py", "src/main.py"])

    def test_head_defaults_to_head(self):
        """Without ``--head``, the checked-out HEAD (feature) is the head."""
        out = self.out_path()
        self.assert_written(self.model_fix(body_with(SRC_PATCH), out, head=None), out,
                            SRC_PATCH, ["src/app.py"])

    def test_repo_defaults_to_the_current_folder(self):
        """Without ``--repo``, the repository is found from the current folder."""
        out = self.out_path()
        outcome = self.model_fix(body_with(SRC_PATCH), out, repo=False, cwd=self.sb.root)
        self.assert_written(outcome, out, SRC_PATCH, ["src/app.py"])


class ModelFixRefusalTests(ModelFixCase):
    """``model-fix`` refuses with exit 1, writes nothing, and removes a stale ``--out`` (step S6
    contract 2)."""

    def run_refused(self, body):
        """Runs ``model-fix`` with a stale ``--out`` and asserts the refusal; returns it."""
        out = self.out_path()
        outcome = self.model_fix(body, out, stale=True)
        self.assert_refused(outcome, out)
        return outcome

    def test_no_model_fix_section(self):
        """A description without ``## Model fix``, or a section without a ```diff block."""
        for name, body in (("no section", "## Why\n\nx\n\n## What\n\ny\n"),
                           ("no block", body_with(None)), ("empty description", "")):
            with self.subTest(case=name):
                self.run_refused(body)

    def test_patch_errors(self):
        """``extract`` or ``changed_paths`` raising PatchError: two blocks, an empty block, an
        unclosed block, an absolute path, a ``..`` part, a path in ``.git/``, a backslash,
        and no file changed."""
        cases = {
            "two blocks": body_with(SRC_PATCH, after="```diff\n" + SRC_PATCH + "```\n"),
            "an empty block": body_with("\n"),
            "unclosed": "## Model fix\n\n```diff\n" + SRC_PATCH,
            "absolute": body_with(rename("src/app.py", "/etc/app.py")),
            "a .. part": body_with(modify("../outside.py")),
            "in .git": body_with(modify(".git/config")),
            "a backslash": body_with(modify("src\\app.py")),
            "no file": body_with("@@ -1 +1 @@\n-VALUE = 1\n+VALUE = 2\n"),
        }
        for name, body in cases.items():
            with self.subTest(case=name):
                self.run_refused(body)

    def test_refused_classes(self):
        """Planted bug "a path outside source accepted": a tests, docs, or config path is
        refused, and stderr names the path with its class on one line: ``tests/**`` and a
        config tests pattern, a document, ``.troy-mode/**``, and ``.github/**``."""
        cases = {
            "tests/**": (modify("tests/test_app.py", "    assert True", "    assert 1"),
                         "tests/test_app.py", "tests"),
            "a config tests pattern": (modify("spec/check_value.py", "CHECK = 1", "CHECK = 2"),
                                       "spec/check_value.py", "tests"),
            "a document": (modify("README.md", "# App", "# The app"), "README.md", "docs"),
            "docs/**": (modify("docs/guide.md", "# Guide", "# The guide"), "docs/guide.md",
                        "docs"),
            ".troy-mode/**": (add(".troy-mode/config.toml", "[limits]"),
                              ".troy-mode/config.toml", "config"),
            ".github/**": (add(".github/workflows/ci.yml", "name: ci"),
                           ".github/workflows/ci.yml", "config"),
        }
        for name, (patch, path, kind) in cases.items():
            with self.subTest(case=name):
                outcome = self.run_refused(body_with(patch))
                lines = [line for line in outcome.stderr.splitlines()
                         if path in line and kind in line.replace(path, "")]
                self.assertTrue(lines, outcome.describe())

    def test_mixed_patch_is_refused(self):
        """A source path beside two refused paths: exit 1, and each refused path is named."""
        patch = SRC_PATCH + add("tests/test_b12_more.py") + modify("README.md", "# App", "# A")
        outcome = self.run_refused(body_with(patch))
        for path in ("tests/test_b12_more.py", "README.md"):
            self.assertIn(path, outcome.stderr)

    def test_config_comes_from_the_merge_base(self):
        """A tests pattern added on main after the PR branched does not refuse a path; one the
        PR drops from its own config still does."""
        with Sandbox(BASE_FILES, CONFIG) as sb:
            sb.branch()
            sb.commit({**TEST_CHANGES, ".troy-mode/config.toml": make_config()},
                      message=BUG_TEST)
            sb.checkout("main")
            sb.commit({".troy-mode/config.toml": make_config(
                paths={"dependencies": ["pyproject.toml"], "tests": ["spec/**", "src/**"]})},
                message="[rules] More tests")
            sb.checkout("feature")
            write_file(sb.tmp, "a.md", body_with(SRC_PATCH))
            write_file(sb.tmp, "b.md", body_with(modify("spec/check_value.py", "CHECK = 1",
                                                        "CHECK = 2")))
            allowed = sb.run_checker("model-fix", "--base", "main", "--body-file",
                                     str(sb.tmp / "a.md"), "--out", str(sb.tmp / "a.patch"),
                                     "--repo", str(sb.root))
            refused = sb.run_checker("model-fix", "--base", "main", "--body-file",
                                     str(sb.tmp / "b.md"), "--out", str(sb.tmp / "b.patch"),
                                     "--repo", str(sb.root))
            self.assert_exit(allowed, 0)
            self.assertTrue((sb.tmp / "a.patch").is_file(), allowed.describe())
            self.assert_refused(refused, sb.tmp / "b.patch")


class ModelFixUsageTests(ModelFixCase):
    """``model-fix`` exits 2 when it cannot run (step S6 contract 2)."""

    def test_bad_options_exit_two(self):
        """A missing ``--base``, ``--body-file``, or ``--out``, or an unknown option."""
        body = str(self.body_file(body_with(SRC_PATCH)))
        out = str(self.out_path())
        cases = {
            "no --base": ["model-fix", "--body-file", body, "--out", out],
            "no --body-file": ["model-fix", "--base", "main", "--out", out],
            "no --out": ["model-fix", "--base", "main", "--body-file", body],
            "unknown option": ["model-fix", "--base", "main", "--body-file", body, "--out", out,
                               "--bogus"],
        }
        for name, args in cases.items():
            with self.subTest(case=name):
                self.assert_exit(run_checker(args + ["--repo", str(self.sb.root)], self.sb.tmp),
                                 2)

    def test_missing_body_file_exits_two(self):
        """A ``--body-file`` that cannot be read."""
        out = self.out_path()
        args = ["model-fix", "--base", "main", "--body-file", str(self.sb.tmp / "none.md"),
                "--out", str(out), "--repo", str(self.sb.root)]
        self.assert_exit(self.sb.run_checker(*args), 2)

    def test_not_a_git_repository_exits_two(self):
        """A folder that is no repository."""
        with tempfile.TemporaryDirectory(prefix="troycheck-plain-") as plain:
            body = Path(plain) / "body.md"
            body.write_text(body_with(SRC_PATCH), encoding="utf-8")
            env = base_env({"GIT_CEILING_DIRECTORIES": str(Path(plain).parent)})
            args = ["model-fix", "--base", "main", "--body-file", str(body), "--out",
                    str(Path(plain) / "p.patch"), "--repo", plain]
            self.assert_exit(run_checker(args, Path(plain), env), 2)

    def test_unknown_base_exits_two(self):
        """A git error, such as a base that is no ref."""
        out = self.out_path()
        self.assert_exit(self.model_fix(body_with(SRC_PATCH), out, base="no-such-ref"), 2)

    def test_invalid_config_exits_two(self):
        """An invalid config at the merge base."""
        with Sandbox(BASE_FILES, "[bogus]\nx = 1\n") as sb:
            sb.branch()
            sb.commit(TEST_CHANGES, message=BUG_TEST)
            write_file(sb.tmp, "body.md", body_with(SRC_PATCH))
            outcome = sb.run_checker("model-fix", "--base", "main", "--body-file",
                                     str(sb.tmp / "body.md"), "--out", str(sb.tmp / "p.patch"),
                                     "--repo", str(sb.root))
        self.assert_exit(outcome, 2)


class ModelFixMainTests(ModelFixCase):
    """``troycheck.cli.main(["model-fix", ...])`` runs the subcommand (step S6 contract 2)."""

    def test_main_runs_model_fix(self):
        """In process: main returns 0 and writes the patch."""
        cli = cli_module()
        out = self.out_path()
        args = ["model-fix", "--base", "main", "--head", "feature", "--body-file",
                str(self.body_file(body_with(SRC_PATCH))), "--out", str(out), "--repo",
                str(self.sb.root)]
        stdout, stderr = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = cli.main(args)
        except SystemExit as exc:
            self.fail(f"main exited {exc.code}: {stderr.getvalue()}")
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertEqual(out.read_bytes().decode("utf-8"), SRC_PATCH)


# ------------------------------------------------------------------ contract 3: R27 in code

def r27(title: str = BUG_TEST, model_fix: str | None = SRC_PATCH,
        model_junit: str | None = GOOD_MODEL, body: str | None = None, junit_cases=None,
        history=(), config: str = CONFIG, changes=None, model_junit_path: str | None = None):
    """Runs ``troy-check code`` on a one-commit PR with the model-fix options.

    Args:
        title: The PR title.
        model_fix: The patch for ``--model-fix``, or None to leave the option out.
        model_junit: The model run's JUnit text for ``--model-junit``, or None to leave the
            option out.
        body: The PR description, or None for no ``--body-file``.
        junit_cases: Test cases of the normal run (``--junit``), or None for none.
        history: Subjects of commits on main before the PR.
        config: The config at the merge base.
        changes: The PR's files; default the bug's test file.
        model_junit_path: A path for ``--model-junit`` that is used as is.

    Returns:
        The outcome.
    """
    extra = []
    if model_fix is not None:
        extra += ["--model-fix", put(model_fix, ".patch")]
    if model_junit_path is not None:
        extra += ["--model-junit", model_junit_path]
    elif model_junit is not None:
        extra += ["--model-junit", put(model_junit, ".xml")]
    return run_code(title, changes or TEST_CHANGES, base_files=BASE_FILES, config=config,
                    history=tuple(history), body=body,
                    junit=[junit(junit_cases)] if junit_cases is not None else [],
                    extra_args=tuple(extra))


class R27SkipTests(PrefetchedCase):
    """R27 skips off a bug's test PR, and the two options are then ignored (contract 3)."""

    OTHER_TITLES = {
        "feature tests": "[F04 4/6 tests] Tests for export",
        "impl": "[F04 5/6 impl] Export",
        "bug fix": "[B12 B/B fix] Crash on empty history",
        "bug test-fix": "[B12 test-fix] Fix the reproduction test of B12",
        "docs": "[docs] Notes",
        "refactor": "[refactor] Tidy",
        "no title kind": "whatever",
    }

    def test_other_titles_skip(self):
        """Every other title skips R27, without the options."""
        for name, title in self.OTHER_TITLES.items():
            with self.subTest(title=name):
                self.assert_rule(r27(title, model_fix=None, model_junit=None), "R27", "skip")

    def test_options_are_ignored_off_a_bug_test_pr(self):
        """A refused patch and a missing model report do not fail R27 or the run there."""
        for name in ("impl", "docs"):
            with self.subTest(title=name):
                out = r27(self.OTHER_TITLES[name], model_fix=modify("tests/test_app.py"),
                          model_junit_path=MISSING,
                          changes={"src/app.py": "VALUE = 3\n"} if name == "impl" else
                          {"docs/notes.md": "# Notes\n"})
                self.assert_rule(out, "R27", "skip")
                self.assert_exit(out, 0)


class R27PatchTests(PrefetchedCase):
    """R27 on the patch: none, a broken one, a refused path (contract 3)."""

    def test_no_patch_fails(self):
        """No ``--model-fix`` and no ``## Model fix`` patch: no description, one without the
        section, and a section without a block. The message starts "No model fix"."""
        bodies = {"no description": None, "no section": "## Why\n\nx\n\n## What\n\ny\n",
                  "no block": body_with(None)}
        for name, body in bodies.items():
            with self.subTest(case=name):
                out = r27(model_fix=None, body=body)
                self.assert_rule(out, "R27", "fail")
                self.assertTrue(out.rule("R27")["message"].startswith(NO_MODEL_FIX),
                                out.describe())
                self.assert_exit(out, 1)

    def test_patch_error_in_the_description_fails(self):
        """``extract`` raising PatchError (two blocks, an empty block, an unclosed one): "No
        model fix", with the error in a detail."""
        bodies = {"two blocks": body_with(SRC_PATCH, after="```diff\n" + SRC_PATCH + "```\n"),
                  "an empty block": body_with("\n"),
                  "unclosed": "## Model fix\n\n```diff\n" + SRC_PATCH}
        for name, body in bodies.items():
            with self.subTest(case=name):
                out = r27(model_fix=None, body=body)
                self.assert_rule(out, "R27", "fail")
                self.assertTrue(out.rule("R27")["message"].startswith(NO_MODEL_FIX),
                                out.describe())
                self.assertTrue([d for d in out.details("R27") if d.get("message")],
                                out.describe())

    def test_bad_paths_in_the_patch_fail(self):
        """A patch with an absolute path, a ``..`` part, or no file at all fails R27."""
        for name, patch in (("absolute", rename("src/app.py", "/etc/app.py")),
                            ("a .. part", modify("../outside.py")),
                            ("no file", "@@ -1 +1 @@\n-VALUE = 1\n+VALUE = 2\n")):
            with self.subTest(case=name):
                self.assert_rule(r27(model_fix=None, body=body_with(patch)), "R27", "fail")

    def test_refused_path_fails(self):
        """Planted bug "a path outside source accepted": one detail per refused path, naming
        it, from ``--model-fix`` and from the description; the config at the merge base
        decides (``spec/**`` holds tests)."""
        patch = (SRC_PATCH + modify("tests/test_app.py", "    assert True", "    assert 1")
                 + modify("spec/check_value.py", "CHECK = 1", "CHECK = 2")
                 + add(".github/workflows/ci.yml", "name: ci"))
        refused = ("tests/test_app.py", "spec/check_value.py", ".github/workflows/ci.yml")
        for name, out in (("--model-fix", r27(model_fix=patch)),
                          ("description", r27(model_fix=None, body=body_with(patch)))):
            with self.subTest(source=name):
                self.assert_rule(out, "R27", "fail")
                for path in refused:
                    self.assertEqual(len(naming(out, "R27", path)), 1, out.describe())
                self.assertEqual(naming(out, "R27", "src/app.py"), [], out.describe())

    def test_each_refused_class_fails(self):
        """Tests, docs, ``.troy-mode/**``, and ``.github/**`` paths each fail R27 alone."""
        cases = {"tests": modify("tests/test_app.py", "    assert True", "    assert 1"),
                 "docs": modify("docs/guide.md", "# Guide", "# The guide"),
                 ".troy-mode": add(".troy-mode/config.toml", "[limits]"),
                 ".github": add(".github/workflows/ci.yml", "name: ci")}
        for name, patch in cases.items():
            with self.subTest(case=name):
                self.assert_rule(r27(model_fix=patch), "R27", "fail")

    def test_dependency_path_is_allowed(self):
        """A dependency file of the config, beside a source file, passes."""
        self.assert_rule(r27(model_fix=DEP_PATCH + SRC_PATCH), "R27", "pass")

    def test_model_fix_option_replaces_the_description(self):
        """``--model-fix`` stands in for the section: it passes with no description, with a
        description without the section, and over a section whose patch would fail."""
        for name, body in (("no description", None), ("no section", "## Why\n\nx\n"),
                           ("a refused section", body_with(modify("README.md", "# App", "# A")))):
            with self.subTest(case=name):
                self.assert_rule(r27(body=body), "R27", "pass")

    def test_description_patch_passes(self):
        """Without ``--model-fix``, the description's patch is the model fix."""
        out = r27(model_fix=None, body=body_with(SRC_PATCH))
        self.assert_rule(out, "R27", "pass")
        self.assert_clean(out)


class R27RunTests(PrefetchedCase):
    """R27 on the run with the model fix: none, unreadable, and the bug's tests (contract 3)."""

    def test_no_model_junit_fails(self):
        """Planted bug "``--model-junit`` passing with no run": without ``--model-junit``, R27
        fails, and its message names ``--model-junit`` and the model fix."""
        for name, body in (("--model-fix", None), ("description", body_with(SRC_PATCH))):
            with self.subTest(source=name):
                out = r27(model_fix=SRC_PATCH if body is None else None, model_junit=None,
                          body=body)
                self.assert_rule(out, "R27", "fail")
                message = out.rule("R27")["message"]
                self.assertIn("--model-junit", message)
                self.assertIn("model fix", message.lower())
                self.assert_exit(out, 1)

    def test_unreadable_model_report_fails(self):
        """A missing file, text that is not XML, and an empty file fail R27 with exit 1, not 2."""
        cases = {"missing": r27(model_junit_path=MISSING),
                 "not xml": r27(model_junit="this is <not xml"),
                 "empty": r27(model_junit="")}
        for name, out in cases.items():
            with self.subTest(case=name):
                self.assert_rule(out, "R27", "fail")
                self.assert_exit(out, 1)

    def test_no_test_of_the_bug_fails(self):
        """A model report without a test of B12: other tests only, another bug's, or none."""
        cases = {"other tests": model_report(tests(PASS, "test_f01_t01_value")),
                 "another bug": model_report(tests(PASS, "test_b13_tabs", "test_b120_x")),
                 "no test": model_report()}
        for name, report in cases.items():
            with self.subTest(case=name):
                self.assert_rule(r27(model_junit=report), "R27", "fail")

    def test_bug_test_not_passing_fails(self):
        """A test of B12 that fails, errors, or is skipped with the fix fails R27, one detail
        naming the test."""
        for status in (FAIL, ERROR, SKIP):
            with self.subTest(status=status):
                out = r27(model_junit=model_report(tests(PASS, B12[0]), tests(status, B12[1])))
                self.assert_rule(out, "R27", "fail")
                self.assertEqual(len(naming(out, "R27", B12[1])), 1, out.describe())
                self.assertEqual(naming(out, "R27", B12[0]), [], out.describe())

    def test_one_detail_per_bug_test(self):
        """Two failing tests of B12: two details, one naming each."""
        out = r27(model_junit=model_report(tests(FAIL, *B12)))
        self.assert_rule(out, "R27", "fail")
        for name in B12:
            self.assertEqual(len(naming(out, "R27", name)), 1, out.describe())

    def test_bug_tests_passing_passes(self):
        """Every test of B12 passes with the fix, and nothing that must pass fails: PASS, and
        a clean run."""
        out = r27()
        self.assert_rule(out, "R27", "pass")
        self.assert_clean(out)

    def test_tag_spellings_of_the_bug(self):
        """A test named ``B12_...`` or ``test_B12-...`` is a test of B12 too."""
        out = r27(model_junit=model_report(tests(PASS, "test_B12-x", "B12_crash")))
        self.assert_rule(out, "R27", "pass")


class R27MustPassTests(PrefetchedCase):
    """With the fix, every test that must pass still passes (contract 3; R10's must_pass)."""

    ACCEPT_F04 = "[F04 6/6 accept] Export history as CSV"
    FIX_B11 = "[B11 B/B fix] Wrong total"

    def run_with(self, *groups, history=(), config=CONFIG):
        """R27 with B12's tests passing and the given other tests in the model report."""
        return r27(model_junit=model_report(tests(PASS, *B12), *groups), history=history,
                   config=config)

    def test_must_pass_tests_failing_fail(self):
        """An untagged test, a test of an accepted feature, and a test of a fixed bug that do
        not pass with the fix: one detail each, naming it."""
        cases = {
            "untagged": ("test_untagged_value", ()),
            "accepted feature": ("test_f04_t01_header", (self.ACCEPT_F04,)),
            "fixed bug": ("test_b11_total", (self.FIX_B11,)),
        }
        for name, (test, history) in cases.items():
            for status in (FAIL, ERROR, SKIP):
                with self.subTest(case=name, status=status):
                    out = self.run_with(tests(status, test), history=history)
                    self.assert_rule(out, "R27", "fail")
                    self.assertEqual(len(naming(out, "R27", test)), 1, out.describe())

    def test_legacy_test_failing_fails(self):
        """An untagged test in a ``[tests] legacy`` file must pass too."""
        config = make_config(paths={"dependencies": ["pyproject.toml"], "tests": ["spec/**"]},
                             extra='[tests]\nlegacy = ["tests/legacy/**"]\n')
        out = self.run_with(tests(FAIL, "test_old", file="tests/legacy/test_old.py"),
                            config=config)
        self.assert_rule(out, "R27", "fail")
        self.assertEqual(len(naming(out, "R27", "test_old")), 1, out.describe())

    def test_open_work_may_fail(self):
        """Tests of a feature not yet accepted and of another open bug may fail with the fix."""
        out = self.run_with(tests(FAIL, "test_f05_t01_watch"), tests(ERROR, "test_b13_tabs"),
                            history=(self.ACCEPT_F04,))
        self.assert_rule(out, "R27", "pass")

    def test_accepted_and_fixed_tests_passing_pass(self):
        """Tests of an accepted feature and a fixed bug that pass with the fix: PASS."""
        out = self.run_with(tests(PASS, "test_f04_t01_header", "test_b11_total"),
                            history=(self.ACCEPT_F04, self.FIX_B11))
        self.assert_rule(out, "R27", "pass")


class R27PlaceTests(CheckTestCase):
    """R27's place in the report, ``--model-fix``'s usage error, and R09 unchanged (contract
    3)."""

    ORDER = ["R04", "R05", "R06", "R07", "R09", "R10", "R11", "R27"]

    @classmethod
    def setUpClass(cls):
        """One bug test PR, checked with the options as JSON and as text."""
        cls.sb = code_sandbox(BUG_TEST, TEST_CHANGES, base_files=BASE_FILES, config=CONFIG)
        cls.addClassCleanup(cls.sb.close)
        cls.options = ["--model-fix", put(SRC_PATCH, ".patch"), "--model-junit",
                       put(GOOD_MODEL, ".xml")]

    def run_options(self, junit_text=None, json_report=True, extra=()):
        """``code`` on the shared PR with the options and an optional normal run."""
        reports = [junit_text] if junit_text is not None else []
        return check_code(self.sb, BUG_TEST, junit=reports, json_report=json_report,
                          extra_args=[*self.options, *extra])

    def test_r27_comes_after_r11(self):
        """The JSON results run R04, R05, R06, R07, R09, R10, R11, R27, each once."""
        out = self.run_options()
        order = [r["rule"] for r in (out.report or {}).get("results", [])]
        self.assertEqual(order, self.ORDER, out.describe())

    def test_text_report_lists_r27_after_r11(self):
        """Without ``--json``, the text report has a line for R27, after R11's."""
        out = self.run_options(json_report=False)
        lines = out.stdout.splitlines()
        found = {rule: next((i for i, line in enumerate(lines)
                             if re.match(rf"^(pass|warn|fail|skip)\s+{rule}\b", line)), None)
                 for rule in ("R11", "R27")}
        self.assertIsNotNone(found["R27"], out.describe())
        self.assertIsNotNone(found["R11"], out.describe())
        self.assertGreater(found["R27"], found["R11"], out.describe())

    def test_unreadable_model_fix_is_a_usage_error(self):
        """A ``--model-fix`` file that cannot be read stops the tool with exit 2, where the
        same run with a readable one reports."""
        self.assert_exit(self.run_options(), 0)
        out = check_code(self.sb, BUG_TEST, extra_args=[
            "--model-fix", str(self.sb.tmp / "none.patch"), "--model-junit",
            put(GOOD_MODEL, ".xml")])
        self.assert_exit(out, 2)

    def test_r09_still_wants_the_bugs_tests_failing(self):
        """R09 reads ``--junit`` as before: B12's tests failing there pass R09 while R27 passes
        on the model run; B12's tests passing there still fail R09."""
        runs = parallel(lambda status: self.run_options(junit(tests(status, *B12))),
                        (FAIL, PASS))
        for status, out, want in zip((FAIL, PASS), runs, ("pass", "fail")):
            with self.subTest(normal_run=status):
                self.assert_rule(out, "R09", want)
        with self.subTest(rule="R27"):
            self.assert_rule(runs[0], "R27", "pass")


if __name__ == "__main__":
    unittest.main()
