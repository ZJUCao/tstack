"""R27: the model fix of a bug's test PR (tstack #148, plan after v0.2 section 4.6).

A bug's test PR, "[B<n> A/B test] ...", carries a model fix in its
description: one ```diff block in a "## Model fix" section. The pack's CI job
writes it to a file with the model-fix subcommand, applies it, runs the
tests into a second JUnit report, and reverses it. R27 then fails the PR with
no patch, a patch that changes files a fix PR may not change, no run, a test
of the bug that fails with the fix, or a test that must pass and fails with
it. The model fix never merges: the Developer writes the fix in PR B.
"""

import re
from pathlib import Path

from .classify import ALLOWED, classify
from .context import PrContext
from .junit import PASSED, ReportError, read_junit, tag_of
from .report import FAIL, PASS, SKIP, Detail, Result
from .testpolicy import RunData, must_pass

SECTION = "## Model fix"
FIX_CLASSES = ALLOWED["fix"]
_FENCE = "```"
_HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")
_DRIVE = re.compile(r"^[A-Za-z]:")
_ESCAPES = {"a": 7, "b": 8, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13, '"': 34, "\\": 92}


class PatchError(Exception):
    """Raised when a model fix cannot be read or names a path outside the repository."""


def _section_blocks(body: str) -> list[tuple[int, int | None, str]]:
    """Finds the fenced blocks of the description's "## Model fix" section.

    Fences count anywhere, so a heading inside another section's code block
    neither starts nor ends the section.

    Returns:
        (first line, last line, info string) of each block that opens in the
        section, 0-based and fences included; last is None for a block that is
        not closed.
    """
    blocks, inside, fence = [], False, None
    for number, line in enumerate(body.replace("\r\n", "\n").split("\n")):
        text = line.rstrip()
        if fence is not None:
            if text == _FENCE:
                if fence[2]:
                    blocks.append((fence[0], number, fence[1]))
                fence = None
        elif text.startswith(_FENCE):
            fence = (number, text[len(_FENCE):].strip(), inside)
        elif text == SECTION:
            inside = True
        elif line.startswith("## "):
            inside = False
    if fence is not None and fence[2]:
        blocks.append((fence[0], None, fence[1]))
    return blocks


def _diff_blocks(body: str) -> list[tuple[int, int | None]]:
    """The ```diff blocks of the "## Model fix" section, as (first, last) 0-based lines."""
    return [(first, last) for first, last, info in _section_blocks(body) if info == "diff"]


def extract(body: str | None) -> str | None:
    """Reads the model fix from a PR description.

    Args:
        body: The PR description, or None.

    Returns:
        The one ```diff block of the "## Model fix" section, joined with LF
        and ending with one LF, blank lines around it left out; None when the
        description has no such section or block.

    Raises:
        PatchError: The section holds more than one ```diff block, the block
            is not closed, or it is empty.
    """
    if body is None:
        return None
    blocks = _diff_blocks(body)
    if not blocks:
        return None
    if len(blocks) > 1:
        raise PatchError(f"the {SECTION} section holds {len(blocks)} ```diff blocks; it must "
                         "hold one")
    first, last = blocks[0]
    if last is None:
        raise PatchError(f"the ```diff block of the {SECTION} section is not closed")
    lines = body.replace("\r\n", "\n").split("\n")[first + 1:last]
    while lines and not lines[-1].strip():
        lines.pop()
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines:
        raise PatchError(f"the ```diff block of the {SECTION} section is empty")
    return "\n".join(lines) + "\n"


def patch_lines(body: str | None) -> set[int]:
    """The 1-based lines of the ```diff blocks of the "## Model fix" section, fences included.

    R20 does not scan them: a patch may hold "{{" or a template comment.
    """
    if body is None:
        return set()
    count = len(body.replace("\r\n", "\n").split("\n"))
    found = set()
    for first, last in _diff_blocks(body):
        found.update(range(first + 1, (count if last is None else last + 1) + 1))
    return found


def _unquote(name: str) -> str:
    """Undoes git's C-style quoting of a path, such as "a/caf\\303\\251.py"."""
    if not (len(name) >= 2 and name.startswith('"') and name.endswith('"')):
        return name
    raw, data, index = name[1:-1], bytearray(), 0
    while index < len(raw):
        char = raw[index]
        if char != "\\" or index + 1 == len(raw):
            data += char.encode("utf-8")
            index += 1
        elif raw[index + 1] in "01234567":
            digits = re.match(r"[0-7]{1,3}", raw[index + 1:]).group(0)
            data.append(int(digits, 8) & 0xFF)
            index += 1 + len(digits)
        else:
            data.append(_ESCAPES.get(raw[index + 1], ord(raw[index + 1])))
            index += 2
    return data.decode("utf-8", errors="replace")


def _git_names(rest: str) -> list[str]:
    """The two names of a "diff --git" line, after "diff --git "."""
    if rest.startswith('"'):
        end = rest.find('"', 1)
        while end > 0 and rest[end - 1] == "\\":
            end = rest.find('"', end + 1)
        if end < 0:
            return [rest]
        return [rest[:end + 1], rest[end + 1:].strip()]
    size = (len(rest) - 1) // 2
    if len(rest) % 2 == 1 and rest[size:size + 3] == " b/" and rest[:size][2:] == rest[size + 3:]:
        return [rest[:size], rest[size + 1:]]
    at = rest.find(" b/")
    return [rest[:at], rest[at + 1:]] if at > 0 else [rest]


def _path(name: str, strip: bool) -> str | None:
    """Turns a name of the patch into a repository path, checking that it stays inside.

    Args:
        name: The name as the patch writes it, maybe quoted, maybe with a
            timestamp after a tab.
        strip: Remove the first part ("a/" or "b/"), as `git apply -p1` does.

    Returns:
        The path, or None for /dev/null.

    Raises:
        PatchError: The path is absolute, leaves the repository, holds a
            backslash, or lies in .git.
    """
    name = _unquote(name.split("\t", 1)[0].strip())
    if name == "/dev/null":
        return None
    if name.startswith("/") or _DRIVE.match(name):
        raise PatchError(f"{name} is an absolute path, not a path in the repository")
    path = name.split("/", 1)[1] if strip and "/" in name else name
    parts = path.split("/")
    if (not path or path.startswith("/") or _DRIVE.match(path) or "\\" in path or ".." in parts
            or parts[0] == ".git"):
        raise PatchError(f"{name} is not a path in the repository")
    return path


def _header_paths(line: str) -> list[str | None]:
    """The paths a header line of the patch names, or [] for any other line."""
    if line.startswith("diff --git "):
        return [_path(name, True) for name in _git_names(line[len("diff --git "):])]
    if line.startswith(("--- ", "+++ ")):
        return [_path(line[4:], True)]
    for word in ("rename from ", "rename to ", "copy from ", "copy to "):
        if line.startswith(word):
            return [_path(line[len(word):], False)]
    return []


def changed_paths(patch: str) -> list[str]:
    """Lists every repository path a patch changes, both sides of a rename or copy.

    Args:
        patch: A unified diff, as `git diff` writes it.

    Returns:
        The paths in order of first appearance, without duplicates.

    Raises:
        PatchError: A path is not in the repository, or the patch changes no file.
    """
    found: dict[str, None] = {}
    old = new = 0
    binary = False
    for line in patch.replace("\r\n", "\n").split("\n"):
        if old > 0 or new > 0:
            mark = line[:1]
            old -= mark in (" ", "-", "")
            new -= mark in (" ", "+", "")
            continue
        if line.startswith("diff --git "):
            binary = False
        elif binary:
            continue
        hunk = _HUNK.match(line)
        if hunk:
            old, new = int(hunk.group(1) or 1), int(hunk.group(2) or 1)
            continue
        if line.startswith(("GIT binary patch", "Binary files ")):
            binary = True
        for path in _header_paths(line):
            if path is not None:
                found.setdefault(path)
    if not found:
        raise PatchError("the model fix changes no file")
    return list(found)


def refused_paths(paths: list[str], config_paths: dict[str, list[str]]) -> list[tuple[str, str]]:
    """The paths that a fix PR may not change, with their classes (R02's classes, D9)."""
    classes = [(path, classify(path, config_paths)) for path in paths]
    return [(path, cls) for path, cls in classes if cls not in FIX_CLASSES]


def refusal(path: str, cls: str) -> str:
    """Says why a path of the model fix is refused."""
    return (f"{path} is in the {cls} path class; a fix PR may change only "
            f"{' and '.join(FIX_CLASSES)}")


def is_bug_test(ctx: PrContext) -> bool:
    """Tells whether the PR is a bug's test PR, "[B<n> A/B test] ..."."""
    return ctx.title is not None and ctx.title.kind == "test"


def _patch_problem(ctx: PrContext, patch_file: str | None) -> Result | None:
    """Checks that the PR has a model fix that changes only what a fix PR may change."""
    try:
        patch = patch_file if patch_file is not None else extract(ctx.body)
    except PatchError as exc:
        return Result("R27", FAIL, f"No model fix: the description's {SECTION} section cannot "
                      "be read.", [Detail(None, None, str(exc))])
    if patch is None or not patch.strip():
        where = "the model fix file is empty" if patch_file is not None else (
            f"the description has no {SECTION} section with one ```diff block")
        return Result("R27", FAIL, f"No model fix: {where} (R27).")
    try:
        paths = changed_paths(patch)
    except PatchError as exc:
        return Result("R27", FAIL, "The model fix cannot be applied.",
                      [Detail(None, None, str(exc))])
    refused = refused_paths(paths, ctx.config.paths)
    if refused:
        return Result("R27", FAIL, "The model fix changes files that a fix PR may not change.",
                      [Detail(path, None, refusal(path, cls)) for path, cls in refused])
    return None


def check_r27(ctx: PrContext, run: RunData, patch_file: str | None,
              model_junit: str | None) -> Result:
    """Checks a bug's test PR against its model fix (R27).

    Args:
        ctx: The PR under check.
        run: The PR's own test run, for the accepted features and fixed bugs.
        patch_file: The text of --model-fix, or None to read the description.
        model_junit: The --model-junit path: the tests run with the model fix.

    Returns:
        SKIP off a bug's test PR. FAIL with no model fix, one that changes a
        file a fix PR may not change, no run with it, an unreadable report, no
        test of the bug in it, or a test of the bug or a test that must pass
        that does not pass with it. PASS otherwise.
    """
    if not is_bug_test(ctx):
        return Result("R27", SKIP, "Not a bug's test PR.")
    problem = _patch_problem(ctx, patch_file)
    if problem:
        return problem
    if model_junit is None:
        return Result("R27", FAIL, "The tests did not run with the model fix: no "
                      "--model-junit report.")
    try:
        tests = read_junit(Path(model_junit))
    except ReportError as exc:
        return Result("R27", FAIL, "The tests with the model fix cannot be read.",
                      [Detail(None, None, str(exc))])
    bug = ctx.title.id
    own = [t for t in tests if (tag := tag_of(t.name)) and tag.bug == bug]
    if not own:
        return Result("R27", FAIL, f"No test of {bug} ran with the model fix.")
    # must_pass leaves out the bug's own tests, which R09 wants failing without the fix.
    required = [t for t in tests if must_pass(tag_of(t.name), ctx, run)]
    fails = [Detail(None, None, f"{t.label} {t.outcome} with the model fix")
             for t in own if t.outcome != PASSED]
    fails += [Detail(None, None, f"{t.label} {t.outcome} with the model fix but must pass")
              for t in required if t.outcome != PASSED]
    if fails:
        return Result("R27", FAIL, f"{len(fails)} tests do not pass with the model fix.", fails)
    return Result("R27", PASS, f"All {len(own)} tests of {bug} pass with the model fix, and all "
                  f"{len(required)} others that must pass did.")
