"""raise-version: the change of a release's [version] PR (R28, tstack #149, F08 design 5.1).

It raises every version file of the working tree, the pack's build file and
each file of [version] files, to the tag's version, in its version line only.
No role runs and nothing is reviewed: the main session commits the files as
"[version] Raise the version to <tag>". The command also lists the other
lines that hold an old version, for who changes each: a prototype for PM4, a
test for TE5 or TE3, and source for a [version] files entry through a [rules]
PR. Like the other engine commands it never commits, pushes, or calls gh.
"""

import re
from pathlib import Path

from troycheck.classify import classify
from troycheck.config import CONFIG_PATH, Config, ConfigError, parse_config
from troycheck.gitio import run_git
from troycheck.version import TITLE, VersionFile, describe, find, key, replace_version, \
    tag_version, version_files

from . import repo as git
from .acceptversion import check_tag
from .errors import FlowError

PROTOTYPES = "docs/prototypes/"
# Who changes another line that holds an old version, by its kind of file.
OWNERS = {"prototype": "PM4", "tests": "TE5 or TE3", "source": "[rules]"}


def _text(root: Path, path: str) -> str | None:
    """Reads a working tree file as UTF-8 text, or None when it is missing or not text."""
    try:
        return (root / path).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _config(root: Path) -> Config:
    """Reads the working tree's .troy-mode/config.toml.

    Raises:
        FlowError: The config is not valid.
    """
    try:
        return parse_config(_text(root, CONFIG_PATH))
    except ConfigError as exc:
        raise FlowError(f"{CONFIG_PATH}: {exc}") from exc


def _kind(path: str, config: Config) -> str | None:
    """The kind of file another old version line is reported for, or None to leave it out."""
    cls = classify(path, config.paths)
    if cls == "docs":
        return "prototype" if path.startswith(PROTOTYPES) else None
    return cls if cls in ("tests", "source") else None


def _others(root: Path, config: Config, files: list[VersionFile], old: list[str]) -> list[dict]:
    """The lines of tracked files, other than the version lines, that hold an old version."""
    if not old:
        return []
    pattern = re.compile(r"(?<![0-9.])(?:" + "|".join(map(re.escape, old)) +
                         r")(?![0-9]|\.[0-9])")
    skip: dict[str, set[int]] = {}
    for vfile in files:
        found = find(_text(root, vfile.path), vfile)
        if found.line is not None:
            skip.setdefault(vfile.path, set()).add(found.line)
    listed = run_git(root, "ls-files", "-z").stdout.decode("utf-8", "replace")
    others = []
    for path in sorted(p for p in listed.split("\0") if p):
        kind = _kind(path, config)
        text = _text(root, path) if kind else None
        if text is None:
            continue
        for index, line in enumerate(text.split("\n")):
            if index not in skip.get(path, set()) and pattern.search(line):
                others.append({"path": path, "line": index + 1, "class": kind,
                               "to": OWNERS[kind]})
    return others


def _plan(root: Path, files: list[VersionFile], tag: str, report: dict) -> dict[str, str]:
    """Reads each version file, fills report["files"] and its problems, and gives the new texts."""
    want = tag_version(tag)
    texts = {}
    for vfile in files:
        text = _text(root, vfile.path)
        found = find(text, vfile)
        report["files"].append({"path": vfile.path, "from": found.version, "to": want,
                                "changed": False})
        if found.state != "ok":
            report["problems"].append(f"{vfile.path} holds {describe(found)}: {vfile.hint}.")
        elif key(found.version) > key(want):
            report["problems"].append(f"{vfile.path} holds {found.version}, higher than {tag}; "
                                      "a version never goes down.")
        elif found.version != want:
            texts[vfile.path] = replace_version(text, found, want)
    return texts


def run_raise_version(args) -> tuple[dict, int]:
    """Raises every version file of the working tree to the tag's version (R28).

    Args:
        args: Parsed options: tag and repo.

    Returns:
        The report and the exit code: 0 when the files were raised or already
        held the tag (`skipped`), 1, and nothing written, when a version file
        is missing, holds no version line or more than one, or holds a higher
        version than the tag's.
    """
    tag = check_tag(args.tag)
    repo = git.need_repo(args.repo)
    config = _config(repo.root)
    files = version_files(config)
    report = {"command": "raise-version", "ok": False, "notes": [], "problems": [], "tag": tag,
              "version": tag_version(tag), "title": TITLE.format(tag=tag),
              "branch": f"troy-mode/version-{tag}", "files": [], "changed": [],
              "skipped": False, "others": []}
    texts = _plan(repo.root, files, tag, report)
    old = sorted({e["from"] for e in report["files"]
                  if e["from"] and key(e["from"]) < key(report["version"])}, key=key)
    report["others"] = _others(repo.root, config, files, old)
    if report["problems"]:
        return report, 1
    if not files:
        report["notes"].append("The project has no version file: no pack build file and no "
                               "[version] files.")
    for entry in report["files"]:
        if entry["path"] in texts:
            (repo.root / entry["path"]).write_bytes(texts[entry["path"]].encode("utf-8"))
            entry["changed"] = True
    report.update(ok=True, changed=list(texts), skipped=not texts)
    return report, 0
