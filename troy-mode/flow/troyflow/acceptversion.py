"""accept-version and release-notes: Troy's acceptance and the tag's notes (F08 design 5.7).

accept-version records Troy's acceptance of a version in its test plan and the
plan's mirror: a row in the acceptance record, the next major version, the
status, and a change-log row. release-notes writes the tag's section of
CHANGELOG.md on origin/main for the GitHub release.

tstack #150 (R29) adds the scenarios of Troy's not run (`--not-run`), the
Chinese notes (`--notes-zh-file`), the statuses that the engine now writes in
the requirements when nothing is left unrun, and the later device test that
Troy asks for (`--device-test --ran`, F08 design 5.10).
"""

import re
from pathlib import Path

from . import repo as git
from .approve import check_date, header_of, next_major, no_change_log, pair_of, rewrite
from .changelog import add_change_log_row, escape, release_section, table_row
from .errors import FlowError
from .repo import MAIN
from .requirements import parse_features
from .versions import ACCEPTANCE_HEADINGS, cell_version, parse_plan, parse_tag, plan_path, \
    section_lines, tables, version_key

STATUS = {"en": "Accepted by Troy on {date}", "zh-CN": "Troy 已于 {date} 验收"}
RESULT = {"en": "Accepted as {tag}", "zh-CN": "已验收为 {tag}"}
NOT_RUN = {"en": "; not run: {ids}", "zh-CN": "；没有运行：{ids}"}
DEVICE_RESULT = {"en": "Device test of {tag}: ran {ids}", "zh-CN": "{tag} 的设备测试：运行了 {ids}"}
CHANGE = {"en": "Accepted by Troy as {tag}.", "zh-CN": "Troy 验收为 {tag}。"}
DEVICE_CHANGE = {"en": "Device test of {tag} by Troy.", "zh-CN": "Troy 完成了 {tag} 的设备测试。"}
USABLE = {"en": "Usable on Troy's devices", "zh-CN": "在 Troy 的设备上可用"}
USABLE_CHANGE = {"en": "{start}: {ids} usable on Troy's devices.",
                 "zh-CN": "{start}：{ids} 在 Troy 的设备上可用。"}
JOIN = {"en": ", ", "zh-CN": "、"}
NONE = {"en": "None", "zh-CN": "无"}
HEADER = {"en": ("Date", "Result", "Troy's notes"), "zh-CN": ("日期", "结果", "Troy 的备注")}
REQUIREMENTS = "docs/requirements.md"
# The features table's columns in each language (F01 templates).
_TABLES = {"en": (("id", "feature", "hard dependencies", "soft dependencies"), "id", "status"),
           "zh-CN": (("编号", "功能"), "编号", "状态")}
_EMPTY = ("", "none", "无", "-")
_NONE_LINES = ("none", "none.", "无", "无。")
_PIPE = re.compile(r"(?<!\\)\|")


def check_tag(tag: str) -> str:
    """Checks --tag: vMAJOR.MINOR.PATCH.

    Raises:
        FlowError: The tag is not of that form.
    """
    if parse_tag(tag) is None:
        raise FlowError(f"--tag {tag!r} is not a tag of the form vMAJOR.MINOR.PATCH")
    return tag


def _notes_text(path: str) -> str:
    """Reads the notes file as one line.

    Raises:
        FlowError: The file cannot be read as UTF-8.
    """
    try:
        text = Path(path).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise FlowError(f"cannot read {path}: {exc}") from exc
    return escape(text)


def _no_notes(text: str) -> bool:
    """Tells whether a notes text says nothing: empty, none, 无, or -."""
    return text.strip().lower() in _EMPTY


def _check_mode(args) -> str:
    """Checks the options of the two modes and returns "acceptance" or "device-test".

    Raises:
        FlowError: A usage error (exit 2): --not-run missing for an acceptance,
            --ran missing for a device test, or an option of the other mode.
    """
    not_run, ran = getattr(args, "not_run", None), getattr(args, "ran", None)
    if getattr(args, "device_test", False):
        if not_run is not None:
            raise FlowError("--not-run belongs to an acceptance, not to --device-test")
        if ran is None:
            raise FlowError("--device-test needs --ran: the scenarios Troy ran")
        return "device-test"
    if ran is not None:
        raise FlowError("--ran belongs to --device-test")
    if not_run is None:
        raise FlowError("--not-run is required: the IDs of Troy's scenarios not run, or none")
    return "acceptance"


def _parts(value: str) -> list[str]:
    """Splits an option's value at commas into stripped, non-empty parts."""
    return [part.strip() for part in value.split(",") if part.strip()]


def pick_ids(value: str, allowed: list[str], option: str, what: str,
             none_ok: bool) -> tuple[list[str], list[str]]:
    """Reads --not-run or --ran against the scenarios it may name (R29).

    Args:
        value: The option's value.
        allowed: The scenario IDs it may name, in the plan's order.
        option: The option's name, for the problems.
        what: What the allowed IDs are, for the problems.
        none_ok: Whether "none" alone is allowed.

    Returns:
        The IDs with the plan's spelling, each once, in the plan's order, and
        the problems.
    """
    parts = _parts(value)
    if not parts:
        return [], [f"{option} names no scenario: give IDs separated by commas"
                    + (", or none." if none_ok else ".")]
    nones = [p for p in parts if p.lower() == "none"]
    if nones:
        if none_ok and len(parts) == 1:
            return [], []
        return [], [f"{option} gives none together with scenario IDs." if none_ok
                    else f"{option} cannot be none: name the scenarios Troy ran."]
    spelled = {sid.lower(): sid for sid in allowed}
    problems = [f"{p} is not one of {what}: {', '.join(allowed) or 'none'}."
                for p in parts if p.lower() not in spelled]
    wanted = {p.lower() for p in parts}
    return [sid for sid in allowed if sid.lower() in wanted], problems


def add_acceptance_row(text: str, cells: list[str], lang: str) -> str | None:
    """Adds a row to the acceptance record, dropping placeholder rows (design 5.7).

    Returns:
        The new text, or None when the document has no acceptance record heading.
    """
    lines = text.split("\n")
    span = section_lines(lines, ACCEPTANCE_HEADINGS)
    if span is None:
        return None
    first, end = span[0] + 1, span[1]
    body = [line.rstrip("\r") for line in lines[first:end]]
    found = tables(body)
    ending = "\r" if lines[span[0]].endswith("\r") else ""
    if not found:
        table = [row + ending for row in ("| " + " | ".join(HEADER[lang]) + " |",
                                          "| --- | --- | --- |", table_row(cells, 3))]
        at = next((first + i for i, line in enumerate(body)
                   if line.strip().lower() in _NONE_LINES), None)
        if at is None:
            lines[first:first] = [ending] + table
        else:
            lines[at:at + 1] = table
        return "\n".join(lines)
    start, header, rows = found[0]
    width = len(header)
    keep = [first + start + 2 + i for i, row in enumerate(rows)
            if not all(cell.strip().lower() in _EMPTY for cell in row)]
    removed = [first + start + 2 + i for i in range(len(rows))
               if first + start + 2 + i not in keep]
    last = first + start + 1 + len(rows)
    ending = "\r" if lines[last].endswith("\r") else ending
    lines.insert(last + 1, table_row(cells, width) + ending)
    for index in sorted(removed, reverse=True):
        del lines[index]
    return "\n".join(lines)


def next_minor(version: str) -> str:
    """Returns the next minor version, for example "1.4" for "1.3" and "0.10" for "0.9"."""
    major, minor = version_key(f"v{version}")
    return f"{major}.{minor + 1}"


def _replace_cell(line: str, column: int, value: str) -> str | None:
    """Replaces one cell of a table row and keeps every other byte, or None without the cell."""
    ending = "\r" if line.endswith("\r") else ""
    parts = _PIPE.split(line.rstrip("\r"))
    if column + 1 >= len(parts) - 1:
        return None
    parts[column + 1] = f" {value} "
    return "|".join(parts) + ending


def set_statuses(text: str, ids: list[str], lang: str) -> str | None:
    """Sets the Status cell of each feature in ids to "Usable on Troy's devices" (R29).

    Returns:
        The new text, or None when the features table, its Status column, or
        one of the features is missing.
    """
    names, id_name, status_name = _TABLES[lang]
    lines = text.split("\n")
    for start, header, rows in tables([line.rstrip("\r") for line in lines]):
        if not all(name in header for name in names):
            continue
        if status_name not in header:
            return None
        column, id_column, done = header.index(status_name), header.index(id_name), set()
        for offset, row in enumerate(rows):
            fid = row[id_column] if id_column < len(row) else ""
            if fid in ids:
                changed = _replace_cell(lines[start + 2 + offset], column, USABLE[lang])
                if changed is None:
                    return None
                lines[start + 2 + offset], done = changed, done | {fid}
        return "\n".join(lines) if done == set(ids) else None
    return None


def _requirements(root: Path, version: str, date: str, start: dict) -> tuple[dict, list, dict]:
    """Raises the version's features to "Usable on Troy's devices" in the requirements (R29).

    Args:
        root: The working tree.
        version: The version, for example "v0.2".
        date: The date of the change.
        start: The change-log row's start in each language.

    Returns:
        The new texts by path, the problems, and the report's fields.
    """
    pair = pair_of(root, REQUIREMENTS)
    found = [header_of(root / p) for p in pair] if pair else []
    if not pair or any(f is None for f in found):
        return {}, [f"{REQUIREMENTS} or its mirror is missing or has no troy-doc header with "
                    "lang and version; the statuses cannot be set."], {}
    versions = {f[1]["version"] for f in found}
    if len(versions) != 1:
        return {}, [f"{pair[0]} and {pair[1]} have different versions: "
                    f"{', '.join(sorted(versions))}."], {}
    ids = [f.id for f in parse_features(found[0][0]) or [] if cell_version(f.version) == version]
    if not ids:
        return {}, [f"{pair[0]} gives {version} no feature; the statuses cannot be set."], {}
    old = versions.pop()
    texts, problems = {}, []
    for path, (text, fields) in zip(pair, found):
        lang = fields["lang"] if fields["lang"] in USABLE else "en"
        updated = set_statuses(text, ids, lang)
        if updated is None:
            problems.append(f"{path} has no features table with a status column for "
                            f"{', '.join(ids)}.")
            continue
        updated = rewrite(updated, {"version": next_minor(old), "updated": date})
        change = USABLE_CHANGE[lang].format(start=start[lang], ids=JOIN[lang].join(ids))
        texts[path] = add_change_log_row(updated, next_minor(old), date, change)
        if texts[path] is None:
            problems.append(no_change_log(path))
    return texts, problems, {"statuses": ids, "requirements": {"from": old, "to": next_minor(old)}}


def _plan_pair(repo, doc: str, report: dict) -> list | None:
    """Reads the plan and its mirror, or records the problem and returns None."""
    pair = pair_of(repo.root, doc)
    found = [header_of(repo.root / p) for p in pair] if pair else []
    if not pair or any(f is None for f in found):
        report["problems"] = [f"{doc} or its mirror is missing or has no troy-doc header with "
                              "lang and version."]
        return None
    versions = {f[1]["version"] for f in found}
    if len(versions) != 1:
        report["problems"] = [f"{pair[0]} and {pair[1]} have different versions: "
                              f"{', '.join(sorted(versions))}."]
        return None
    return list(zip(pair, found))


def _choose(args, mode: str, tag: str, plan, doc: str) -> tuple[dict, list[str]]:
    """Reads the scenarios of --not-run or --ran, and what the row and the statuses need."""
    if mode == "acceptance":
        troy = [s.id for s in plan.by("Troy")]
        ids, problems = pick_ids(args.not_run, troy, "--not-run",
                                 f"Troy's scenarios in {doc}", True)
        return {"ids": ids, "left": ids, "raise": not ids and parse_tag(tag)[1] == 0}, problems
    if parse_tag(tag)[1] != 0:
        return {}, [f"--device-test takes the version's first tag, {parse_tag(tag)[0]}.0, "
                    f"not {tag}."]
    if tag not in plan.accepted_tags:
        return {}, [f"{tag} has no acceptance row in {doc}."]
    if not plan.not_run:
        return {}, [f"{tag} left no scenario unrun: nothing to record."]
    order = [s.id for s in plan.scenarios if s.id in plan.not_run]
    order += [sid for sid in plan.not_run if sid not in order]
    ran, problems = pick_ids(args.ran, order, "--ran", f"the scenarios {tag} left unrun", False)
    left = [sid for sid in order if sid not in ran]
    return {"ids": ran, "left": left, "raise": not left}, problems


def _result_cell(mode: str, tag: str, choice: dict, lang: str) -> str:
    """The row's Result cell in one language."""
    join = JOIN[lang]
    if mode == "acceptance":
        result = RESULT[lang].format(tag=tag)
        return result + (NOT_RUN[lang].format(ids=join.join(choice["ids"])) if choice["ids"]
                         else "")
    result = DEVICE_RESULT[lang].format(tag=tag, ids=join.join(choice["ids"]))
    return result + (NOT_RUN[lang].format(ids=join.join(choice["left"])) if choice["left"]
                     else "")


def _plan_texts(files: list, mode: str, tag: str, date: str, choice: dict, notes: dict,
                report: dict) -> dict:
    """The plan and its mirror with the row, the header, and the change-log row."""
    texts = {}
    old = files[0][1][1]["version"]
    new = next_major(old) if mode == "acceptance" else next_minor(old)
    for path, (text, fields) in files:
        lang = fields["lang"] if fields["lang"] in STATUS else "en"
        cells = [date, _result_cell(mode, tag, choice, lang), notes[lang] or NONE[lang]]
        updated = add_acceptance_row(text, cells, lang)
        if updated is None:
            report["problems"].append(f"{path} has no acceptance record section.")
            continue
        values = {"version": new, "updated": date}
        if mode == "acceptance":
            values["status"] = STATUS[lang].format(date=date)
        change = (CHANGE if mode == "acceptance" else DEVICE_CHANGE)[lang].format(tag=tag)
        texts[path] = add_change_log_row(rewrite(updated, values), new, date, change)
        if texts[path] is None:
            report["problems"].append(no_change_log(path))
    report["version"] = {"from": old, "to": new}
    return texts


def run_accept_version(args) -> tuple[dict, int]:
    """Records Troy's acceptance of a version, or a later device test, in its test plan.

    Args:
        args: Parsed options: tag, notes_file, notes_zh_file, not_run, or
            device_test and ran, date, and repo.

    Returns:
        The report and the exit code: 1, and nothing changed, when a file,
        its header, its acceptance record, or its change-log table is missing
        (F07 D201), the versions differ, a scenario is not one it may name, the
        notes are in one language only, or the statuses cannot be set (R29).
    """
    tag = check_tag(args.tag)
    date = check_date(args.date)
    mode = _check_mode(args)
    notes = {"en": _notes_text(args.notes_file), "zh-CN": _notes_text(args.notes_zh_file)}
    notes = {lang: "" if _no_notes(text) else text for lang, text in notes.items()}
    repo = git.need_repo(args.repo)
    doc = plan_path(parse_tag(tag)[0])
    report = {"command": "accept-version", "ok": False, "notes": [], "problems": [], "tag": tag,
              "plan": doc, "mode": mode}
    files = _plan_pair(repo, doc, report)
    if files is None:
        return report, 1
    plan = parse_plan(files[0][1][0].replace("\r\n", "\n"))
    choice, problems = _choose(args, mode, tag, plan, doc)
    if bool(notes["en"]) != bool(notes["zh-CN"]):
        problems.append("Troy's notes are in one language only: write them in both "
                        "--notes-file and --notes-zh-file, or none in both.")
    if problems:
        report["problems"] = problems
        return report, 1
    texts = _plan_texts(files, mode, tag, date, choice, notes, report)
    fields = {"statuses": [], "requirements": None}
    if choice["raise"] and not report["problems"]:
        start = {lang: (CHANGE if mode == "acceptance" else DEVICE_CHANGE)[lang]
                 .format(tag=tag).rstrip(".。") for lang in ("en", "zh-CN")}
        more, problems, fields = _requirements(repo.root, parse_tag(tag)[0], date, start)
        report["problems"] += problems
        texts.update(more)
    if report["problems"]:
        return report, 1
    for path, text in texts.items():
        (repo.root / path).write_bytes(text.encode("utf-8"))
    report.update(ok=True, plan=files[0][0], mirror=files[1][0], updated=date,
                  changed=list(texts), **fields)
    if mode == "acceptance":
        report["not_run"] = choice["ids"]
    else:
        report.update(ran=choice["ids"], left=choice["left"])
    return report, 0


def run_release_notes(args) -> tuple[dict, int]:
    """Writes the tag's section of CHANGELOG.md on origin/main to --out (design 5.7).

    Returns:
        The report and the exit code: 1 when the changelog or its section is missing.
    """
    tag = check_tag(args.tag)
    repo = git.need_repo(args.repo)
    report = {"command": "release-notes", "ok": False, "notes": [], "problems": [], "tag": tag,
              "source": "CHANGELOG.md", "out": args.out}
    text = git.read(repo, MAIN, "CHANGELOG.md") if git.commit_of(repo, MAIN) else None
    if text is None:
        report["problems"] = ["CHANGELOG.md is not on origin/main."]
        return report, 1
    section = release_section(text, tag)
    if section is None:
        report["problems"] = [f"CHANGELOG.md on origin/main has no section for {tag}."]
        return report, 1
    try:
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(section)
    except OSError as exc:
        raise FlowError(f"cannot write {args.out}: {exc}") from exc
    report["ok"] = True
    return report, 0
