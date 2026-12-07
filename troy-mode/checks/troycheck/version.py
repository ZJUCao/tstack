"""The project's version files and R28, the [version] PR (tstack #149).

Each release first raises the project's version to its tag in one PR titled
"[version] Raise the version to <tag>". The version lives in the language
pack's build file and in each file of [version] files in the config. That PR
changes only those version lines, every one of them to the tag; no other PR
changes a version, and a release PR merges only when every version file holds
its tag. The flow engine reads the same files, so its release step and its
raise-version command use this module too.
"""

import re
from dataclasses import dataclass

from .config import Config
from .context import PrContext
from .gitio import read_blob
from .report import FAIL, PASS, Detail, Result
from .titles import TAG

RULE = "R28"
TITLE = "[version] Raise the version to {tag}"
_RELEASE = re.compile(rf"Release ({TAG})")
_TRIPLE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
_TABLE = re.compile(r"^\s*\[")
_PROJECT_TABLE = re.compile(r"^\s*\[project\]\s*$")
_PROJECT_CALL = re.compile(r"^\s*project\s*\(", re.IGNORECASE)
PYTHON_VERSION = r'^version\s*=\s*"(?P<version>[0-9]+\.[0-9]+\.[0-9]+)"\s*$'
CMAKE_VERSION = r"\bVERSION\s+(?P<version>[0-9]+\.[0-9]+\.[0-9]+)(?=[\s)]|$)"


@dataclass(frozen=True)
class VersionFile:
    """A file that holds the project's version.

    Attributes:
        path: Repository path with "/" separators.
        pattern: Matches the version line; its group "version" is the version.
        scope: Where the version line may be: "project-table" (pyproject.toml's
            [project] table), "project-call" (CMakeLists.txt's first project()
            command), or "file" (any line, for [version] files).
        hint: How to give the file a version when it holds none.
    """

    path: str
    pattern: re.Pattern
    scope: str
    hint: str


@dataclass(frozen=True)
class Found:
    """What a version file holds.

    Attributes:
        state: "ok", "missing" (no file), "none" (no version line), or
            "several" (more than one).
        version: The version "X.Y.Z" when the state is "ok", else None.
        line: The 0-based index of the version line when the state is "ok".
        span: Where the version is in that line, as (start, end).
    """

    state: str
    version: str | None = None
    line: int | None = None
    span: tuple[int, int] | None = None


BUILD_FILES = {
    "python": VersionFile("pyproject.toml", re.compile(PYTHON_VERSION), "project-table",
                          'add version = "X.Y.Z" to the [project] table'),
    "cpp": VersionFile("CMakeLists.txt", re.compile(CMAKE_VERSION), "project-call",
                       "add VERSION X.Y.Z to its project() in a [refactor] PR"),
}


def version_files(config: Config) -> list[VersionFile]:
    """The project's version files: the pack's build file, then [version] files in order."""
    found = []
    build = BUILD_FILES.get(config.lang.get("name", ""))
    if build is not None:
        found.append(build)
    for entry in config.version_files:
        found.append(VersionFile(entry["path"], re.compile(entry["pattern"]), "file",
                                 "its [version] files pattern must match one line"))
    return found


def tag_version(tag: str) -> str:
    """The version a tag stands for: "v0.2.0" is "0.2.0"."""
    return tag[1:] if tag.startswith("v") else tag


def key(version: str) -> tuple[int, ...]:
    """The numbers of a version "X.Y.Z", for comparing versions."""
    return tuple(int(part) for part in version.split("."))


def _lines(text: str) -> list[str]:
    """The lines of a text, each without its line ending."""
    return [line.removesuffix("\r") for line in text.split("\n")]


def _span(lines: list[str], scope: str) -> range:
    """The indices of the lines where a version line may be."""
    if scope == "file":
        return range(len(lines))
    if scope == "project-table":
        start = next((i for i, line in enumerate(lines) if _PROJECT_TABLE.match(line)), None)
        if start is None:
            return range(0)
        end = next((i for i in range(start + 1, len(lines)) if _TABLE.match(lines[i])),
                   len(lines))
        return range(start + 1, end)
    start = next((i for i, line in enumerate(lines) if _PROJECT_CALL.match(line)), None)
    if start is None:
        return range(0)
    end = next((i for i in range(start, len(lines)) if ")" in lines[i]), len(lines) - 1)
    return range(start, end + 1)


def find(text: str | None, vfile: VersionFile) -> Found:
    """Reads the version a file holds.

    Args:
        text: The file's text, or None when the file does not exist.
        vfile: The version file it is.

    Returns:
        "ok" with the version, its line, and its place in the line when
        exactly one line holds a version X.Y.Z; else "missing", "none", or
        "several".
    """
    if text is None:
        return Found("missing")
    lines = _lines(text)
    hits = [(i, m) for i in _span(lines, vfile.scope) if (m := vfile.pattern.search(lines[i]))]
    if len(hits) > 1:
        return Found("several")
    if not hits or not _TRIPLE.fullmatch(hits[0][1].group("version")):
        return Found("none")
    index, match = hits[0]
    return Found("ok", match.group("version"), index, match.span("version"))


def describe(found: Found) -> str:
    """Says what a file holds, for messages: "0.1.0", "no version line", and so on."""
    return {"ok": found.version, "missing": "no file", "none": "no version line",
            "several": "more than one version line"}[found.state]


def replace_version(text: str, found: Found, version: str) -> str:
    """Puts a new version in a file's version line, keeping every other byte."""
    lines = text.split("\n")
    start, end = found.span
    line = lines[found.line]
    lines[found.line] = line[:start] + version + line[end:]
    return "\n".join(lines)


def only_version_line(base: str | None, head: str | None, vfile: VersionFile) -> bool:
    """Tells whether a file's change is its version line alone: no other line changed."""
    old, new = find(base, vfile), find(head, vfile)
    if old.state != "ok" or new.state != "ok" or old.line != new.line:
        return False
    before, after = base.split("\n"), head.split("\n")
    if len(before) != len(after):
        return False
    return all(a == b for i, (a, b) in enumerate(zip(before, after)) if i != old.line)


def version_line_change(ctx: PrContext, path: str) -> bool:
    """Tells whether a changed path is a version file whose only change is its version line."""
    vfile = next((f for f in version_files(ctx.config) if f.path == path), None)
    if vfile is None:
        return False
    return only_version_line(read_blob(ctx.repo, ctx.base, path),
                             read_blob(ctx.repo, ctx.head, path), vfile)


def release_tag(ctx: PrContext) -> str | None:
    """The tag of a release PR, "[docs] Release vX.Y.Z", or None for any other PR."""
    title = ctx.title
    if title is None or title.kind != "docs":
        return None
    match = _RELEASE.fullmatch(title.summary)
    return match.group(1) if match else None


def _changed(ctx: PrContext) -> list[str]:
    """Every changed path once, in order, both paths of a rename included."""
    return list(dict.fromkeys(ctx.changed_paths()))


def _raise_problems(ctx: PrContext, vfile: VersionFile, want: str,
                    changed: list[str]) -> list[Detail]:
    """What is wrong with one version file in a [version] PR."""
    base = read_blob(ctx.repo, ctx.base, vfile.path)
    head = read_blob(ctx.repo, ctx.head, vfile.path)
    now = find(head, vfile)
    line = now.line + 1 if now.line is not None else None
    found = []
    if now.version != want:
        found.append(Detail(vfile.path, line, f"holds {describe(now)}, not {want}"))
    if vfile.path not in changed:
        return found
    old = find(base, vfile)
    if old.state != "ok":
        found.append(Detail(vfile.path, None, f"held {describe(old)} at the base"))
    elif key(old.version) >= key(want):
        found.append(Detail(vfile.path, None, f"held {old.version} at the base, which is not "
                                              f"lower than {want}"))
    elif not only_version_line(base, head, vfile):
        found.append(Detail(vfile.path, None, "changes lines other than its version line"))
    return found


def _version_pr(ctx: PrContext, files: list[VersionFile], tag: str) -> Result:
    """(a) A [version] PR changes only version lines, raising every version file to its tag."""
    want = tag_version(tag)
    if not files:
        return Result(RULE, FAIL, "The project has no version file: no pack build file and "
                                  "no [version] files.")
    paths = {f.path for f in files}
    changed = _changed(ctx)
    fails = [Detail(p, None, "changed, but it is not a version file")
             for p in changed if p not in paths]
    for vfile in files:
        fails += _raise_problems(ctx, vfile, want, changed)
    if fails:
        return Result(RULE, FAIL, f"The [version] PR does not raise the version to {want} "
                                  "alone, in every version file.", fails)
    return Result(RULE, PASS, f"Every version file holds {want}, and only version lines "
                              "changed.")


def _release_pr(ctx: PrContext, files: list[VersionFile], tag: str) -> Result:
    """(b) A release PR merges only when every version file holds its tag."""
    want = tag_version(tag)
    fails = []
    for vfile in files:
        now = find(read_blob(ctx.repo, ctx.head, vfile.path), vfile)
        if now.version != want:
            fails.append(Detail(vfile.path, None, f"holds {describe(now)}, not {want}: the "
                                                  f"[version] PR for {tag} goes first"))
    if fails:
        return Result(RULE, FAIL, f"{len(fails)} version files do not hold {want}.", fails)
    if not files:
        return Result(RULE, PASS, "No version files.")
    return Result(RULE, PASS, f"Every version file holds {want}.")


def _other_pr(ctx: PrContext, files: list[VersionFile]) -> Result:
    """(c) No other PR changes a version that a file held at the base."""
    changed = _changed(ctx)
    fails = []
    for vfile in files:
        if vfile.path not in changed:
            continue
        old = find(read_blob(ctx.repo, ctx.base, vfile.path), vfile)
        if old.state != "ok":
            continue
        now = find(read_blob(ctx.repo, ctx.head, vfile.path), vfile)
        if now.version != old.version:
            fails.append(Detail(vfile.path, None, f"changes the version from {old.version} to "
                                                  f"{describe(now)}"))
    if fails:
        return Result(RULE, FAIL, "Only a [version] PR changes the version.", fails)
    return Result(RULE, PASS, "No version changed.")


def check_r28(ctx: PrContext) -> Result:
    """Checks the project's version (R28).

    Args:
        ctx: The PR under check; the config is the merge base's.

    Returns:
        For a "[version] Raise the version to <tag>" PR, FAIL unless it changes
        only version lines and every version file then holds the tag's version,
        raised from a lower one. For "[docs] Release <tag>", FAIL unless every
        version file holds the tag's version. For any other PR, FAIL when a
        version file's version changes. PASS otherwise.
    """
    files = version_files(ctx.config)
    if ctx.title is not None and ctx.title.kind == "version":
        return _version_pr(ctx, files, ctx.title.id)
    tag = release_tag(ctx)
    if tag is not None:
        return _release_pr(ctx, files, tag)
    return _other_pr(ctx, files)
