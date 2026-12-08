"""Shared fixtures for the step S8 tests: an acceptance without some device-test scenarios (R29).

Written from the step S8 contract (tstack #150; the plan after v0.2, section 4.8) before the
code. Two kinds of fixtures:

- For ``accept-version`` (contract 1 to 3), which works on the working tree: a project whose
  requirements have a features table in both languages with features of three versions
  (F01 and F02 in v0.1, F03, F05, and F06 in v0.2, F04 in v0.3 between them), a change log in
  both, and a troy-doc header (version 1.3), and whose v0.2 version test plan has four
  scenarios Troy runs (v0.2-S16 to v0.2-S18 in section 2, v0.2-S19 in section 3) and two Claude
  runs (v0.2-S01 and v0.2-S20). ``accept_runs`` runs one clone per case, side by side, and keeps
  the bytes of the four files before and after.
- For ``status``, ``issues``, and ``retro`` (contract 4 to 7), which read ``origin/main``: v0.1's
  plan from ``issues_helpers.plan_pair`` (Troy runs v0.1-S02, v0.1-S04, and v0.1-S05), released
  with an acceptance record given row by row, and the closing comments' exact bodies (contract
  6.4).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import Mapping, Optional, Sequence

from flow_helpers import (
    F01, F02, F03, F04, F05, PLAN_DATE, REQUIREMENTS, REQUIREMENTS_ZH, Feature, Outcome, Project,
    base_files, base_step, bug_step, front_matter, md_table, parallel, release_step,
    version_plan_path, version_plan_text,
)
from issues_helpers import (
    EN_DEVICES, EN_PERF, EN_SCENARIOS, TAG, ZH_DEVICES, ZH_PERF, ZH_SCENARIOS, ZH_STATUS,
    project_files, release_steps,
)

# ------------------------------------------------------------ words

USABLE = "Usable on Troy's devices"
USABLE_ZH = "在 Troy 的设备上可用"
DAY = "2026-12-01"
ACCEPTED_DAY = "2026-11-29"
TAG2 = "v0.2.0"
EN2 = version_plan_path("v0.2")
ZH2 = version_plan_path("v0.2", "zh-CN")
WATCHED = (EN2, ZH2, REQUIREMENTS, REQUIREMENTS_ZH)
REQ_STATUS = "Approved by Troy on 2026-11-20"
REQ_STATUS_ZH = "Troy 已于 2026-11-20 批准"
REQ_UPDATED = "2026-11-20"

# ------------------------------------------------- the requirements

F06 = Feature("F06", "Export totals", hard=("F03",))
FEATURES = (replace(F01, status=USABLE), replace(F02, status=USABLE),
            replace(F03, version="v0.2", status="Passes tests on main"),
            replace(F04, version="v0.3"),
            replace(F05, version="v0.2", status="Ran for real on Troy's PC"),
            replace(F06, version="v0.2", status="Passes tests on main"))
# v0.2's features in table order, with F04 (v0.3) between F03 and F05.
V2_IDS = ("F03", "F05", "F06")
NAMES_ZH = {"F01": "数单词", "F02": "数行数", "F03": "数字符", "F04": "报告总数",
            "F05": "监视文件夹", "F06": "导出总数"}
STATUS_ZH = dict(ZH_STATUS)
LOG_EN = (("1.0", "2026-11-01", "First version."), ("1.3", REQ_UPDATED, "Moved F06 to v0.2."))
LOG_ZH = (("1.0", "2026-11-01", "第一版。"), ("1.3", REQ_UPDATED, "把 F06 移到 v0.2。"))


def with_status(features: Sequence[Feature], ids: Sequence[str], status: str = USABLE) -> tuple:
    """The features with the Status of the given IDs replaced."""
    return tuple(replace(f, status=status) if f.id in ids else f for f in features)


def _versions_table(features: Sequence[Feature], header: Sequence[str]) -> str:
    """Section 6's version plan table, versions in order of first appearance."""
    order: list = []
    for item in features:
        if item.version not in order:
            order.append(item.version)
    rows = [(v, ", ".join(f.id for f in features if f.version == v)) for v in order]
    return md_table(header, rows, "None")


def requirements_en(features: Sequence[Feature] = FEATURES, version: str = "1.3",
                    updated: str = REQ_UPDATED, status: str = REQ_STATUS,
                    log: Optional[Sequence] = LOG_EN, header: bool = True,
                    status_column: bool = True) -> str:
    """The English requirements with a features table, a version plan, and a change log.

    Args:
        features: The features table's rows, in order.
        version: The header's version.
        updated: The header's date.
        status: The header's status.
        log: The change log's rows, or None for no change-log section.
        header: Whether the troy-doc header (front matter) is there.
        status_column: Whether the features table has its Status column.

    Returns:
        The document text, LF line endings.
    """
    names = ["ID", "Feature", "Hard dependencies", "Soft dependencies", "Version"]
    rows = []
    for item in features:
        row = [item.id, item.name, ", ".join(item.hard) or "None",
               ", ".join(item.soft) or "None", item.version]
        rows.append(row + ([item.status] if status_column else []))
    head = (front_matter("requirements", "en", version, "requirements.zh-CN.md", status, updated)
            if header else "")
    text = (head + "# wordcount requirements\n\n## 1. Goal\n\nCount words in text files.\n\n"
            "## 4. Features\n\n" + md_table(names + (["Status"] if status_column else []),
                                             rows, "None")
            + "\n## 5. Dependency graph and order\n\nTopological order: "
            + ", ".join(f.id for f in features) + "\n\n## 6. Version plan\n\n"
            + _versions_table(features, ("Version", "Features")))
    if log is not None:
        text += "\n## 7. Change log\n\n" + md_table(("Version", "Date", "Change"), log, "None")
    return text


def requirements_zh(features: Sequence[Feature] = FEATURES, version: str = "1.3",
                    updated: str = REQ_UPDATED, status: str = REQ_STATUS_ZH,
                    log: Optional[Sequence] = LOG_ZH, header: bool = True,
                    status_column: bool = True, drop: Sequence[str] = (),
                    statuses: Optional[Mapping[str, str]] = None) -> str:
    """The Chinese mirror with a features table (``编号``, ``功能``, ``状态``) and a change log.

    Args:
        features: The English table's rows; each Chinese Status is translated.
        version: The header's version.
        updated: The header's date.
        status: The header's status.
        log: The change log's rows, or None for no change-log section.
        header: Whether the troy-doc header is there.
        status_column: Whether the features table has its ``状态`` column.
        drop: Feature IDs left out of the Chinese table.
        statuses: Feature ID mapped to a Chinese Status cell that replaces the translation.

    Returns:
        The document text, LF line endings.
    """
    names = ["编号", "功能", "硬依赖", "软依赖", "版本"]
    rows = []
    for item in features:
        if item.id in drop:
            continue
        cell = (statuses or {}).get(item.id) or STATUS_ZH.get(item.status, item.status)
        row = [item.id, NAMES_ZH[item.id], ", ".join(item.hard) or "无",
               ", ".join(item.soft) or "无", item.version]
        rows.append(row + ([cell] if status_column else []))
    head = (front_matter("requirements", "zh-CN", version, "requirements.md", status, updated)
            if header else "")
    text = (head + "# wordcount 需求\n\n## 1. 目标\n\n统计文本文件中的单词数。\n\n## 4. 功能点\n\n"
            + md_table(names + (["状态"] if status_column else []), rows, "无")
            + "\n## 5. 依赖图和顺序\n\n拓扑顺序：" + ", ".join(f.id for f in features)
            + "\n\n## 6. 版本计划\n\n" + _versions_table(features, ("版本", "功能")))
    if log is not None:
        text += "\n## 7. 修改记录\n\n" + md_table(("版本", "日期", "修改"), log, "无")
    return text


def raised_requirements(change_en: str, change_zh: str, version: str = "1.4",
                        updated: str = DAY, ids: Sequence[str] = V2_IDS,
                        old: str = "1.3") -> dict:
    """Both requirements files as ``accept-version`` leaves them after raising the statuses.

    Args:
        change_en: The English change-log row's text.
        change_zh: The Chinese change-log row's text.
        version: The raised header version.
        updated: The date.
        ids: The features whose Status becomes "Usable on Troy's devices".
        old: The version the change log's last row has (only used for the 0.9 case).

    Returns:
        Paths mapped to the expected text (LF).
    """
    raised = with_status(FEATURES, ids)
    log_en = tuple((old if r[0] == "1.3" else r[0], r[1], r[2]) for r in LOG_EN)
    log_zh = tuple((old if r[0] == "1.3" else r[0], r[1], r[2]) for r in LOG_ZH)
    return {REQUIREMENTS: requirements_en(raised, version, updated,
                                          log=log_en + ((version, updated, change_en),)),
            REQUIREMENTS_ZH: requirements_zh(raised, version, updated,
                                             log=log_zh + ((version, updated, change_zh),))}


def requirements_pair(version: str = "1.3", **kwargs) -> dict:
    """Both requirements files at one version, as the fixtures' starting point."""
    log_en = tuple((version if r[0] == "1.3" else r[0], r[1], r[2]) for r in LOG_EN)
    log_zh = tuple((version if r[0] == "1.3" else r[0], r[1], r[2]) for r in LOG_ZH)
    return {REQUIREMENTS: requirements_en(version=version, log=log_en, **kwargs),
            REQUIREMENTS_ZH: requirements_zh(version=version, log=log_zh, **kwargs)}


# ---------------------------------------------------- the v0.2 plan

SCENARIOS2_EN = (
    ("v0.2-S01", "Count characters in a file", "Claude", "Run wc -m on a file of five letters",
     "Prints 5"),
    ("v0.2-S16", "Count characters on Troy's laptop", "Troy", "Run wc -m notes.txt in a terminal",
     "Prints the count"),
    ("v0.2-S17", "Watch a folder on the laptop", "Troy", "Run wc --watch notes and add a file",
     "The new file's count shows"),
    ("v0.2-S18", "Export totals on the phone", "Troy", "Run wc --export on the phone",
     "A totals file appears"),
)
SCENARIOS2_ZH = (
    ("v0.2-S01", "统计文件里的字符", "Claude", "对五个字母的文件运行 wc -m", "显示 5"),
    ("v0.2-S16", "在 Troy 的笔记本上统计字符", "Troy", "在终端里运行 wc -m notes.txt", "显示统计结果"),
    ("v0.2-S17", "在笔记本上监视文件夹", "Troy", "运行 wc --watch notes，再加一个文件", "显示新文件的统计"),
    ("v0.2-S18", "在手机上导出总数", "Troy", "在手机上运行 wc --export", "出现一个总数文件"),
)
PERF2_EN = (("v0.2-S19", "PT01", "100 MB file", "3 runs", "Troy's laptop", "Troy"),
            ("v0.2-S20", "PT02", "10 MB file", "1 run", "Troy's PC", "Claude"))
PERF2_ZH = (("v0.2-S19", "PT01", "100 MB 文件", "3 次", "Troy 的笔记本", "Troy"),
            ("v0.2-S20", "PT02", "10 MB 文件", "1 次", "Troy 的电脑", "Claude"))
TROY2 = ("v0.2-S16", "v0.2-S17", "v0.2-S18", "v0.2-S19")
FIRST_LOG = {"en": ("0.1", PLAN_DATE, "First draft."), "zh-CN": ("0.1", PLAN_DATE, "初稿。")}


def zh_result(cell: str) -> str:
    """An English Result cell of the acceptance record as the Chinese mirror writes it.

    ``Accepted as X; not run: A, B`` becomes ``已验收为 X；没有运行：A、B``; ``Device test of X:
    ran A, B; not run: C`` becomes ``X 的设备测试：运行了 A、B；没有运行：C``; ``Accepted as X``
    becomes ``已验收为 X``; ``Not accepted`` becomes ``未验收``; ``None`` becomes ``无``.
    """
    if cell == "None":
        return "无"
    if cell == "Not accepted":
        return "未验收"
    match = re.fullmatch(r"Device test of (\S+): ran ([^;]+?)(?:; not run: (.+))?", cell)
    if match:
        text = f"{match.group(1)} 的设备测试：运行了 {match.group(2).replace(', ', '、')}"
        if match.group(3):
            text += f"；没有运行：{match.group(3).replace(', ', '、')}"
        return text
    match = re.fullmatch(r"Accepted as (\S+?)(?:; not run: (.+))?", cell)
    if match:
        text = f"已验收为 {match.group(1)}"
        if match.group(2):
            text += f"；没有运行：{match.group(2).replace(', ', '、')}"
        return text
    return cell


def zh_rows(rows: Sequence) -> list:
    """English acceptance rows ``(Date, Result, notes)`` as the mirror writes them."""
    return [(date, zh_result(result), "无" if notes == "None" else notes)
            for date, result, notes in rows]


def plan2_text(lang: str = "en", doc_version: str = "0.1", status: Optional[str] = None,
               updated: str = PLAN_DATE, acceptance=None, log: Sequence = (),
               scenarios: Optional[Sequence] = None) -> str:
    """v0.2's version test plan or its mirror.

    Args:
        lang: ``en`` or ``zh-CN``.
        doc_version: The header's version.
        status: The header's status, or None for the draft status.
        updated: The header's date.
        acceptance: The acceptance rows in this file's language, or None for one row of
            empty cells.
        log: Change-log rows after the first-draft row (dated ``PLAN_DATE``).
        scenarios: Section 2's rows in this language, or None for the fixture's.

    Returns:
        The document text, LF line endings.
    """
    english = lang == "en"
    if scenarios is None:
        scenarios = SCENARIOS2_EN if english else SCENARIOS2_ZH
    return version_plan_text("v0.2", list(V2_IDS), lang, scenarios=scenarios,
                             perf=PERF2_EN if english else PERF2_ZH,
                             devices=EN_DEVICES if english else ZH_DEVICES,
                             doc_version=doc_version, status=status, updated=updated,
                             acceptance=acceptance,
                             change_log=[FIRST_LOG[lang], *log])


def plan2_pair(rows: Optional[Sequence] = None, doc_version: str = "0.1",
               status: Optional[str] = None, updated: str = PLAN_DATE,
               log: Sequence = (), log_zh: Sequence = (), zh: Optional[Sequence] = None,
               scenarios: Optional[tuple] = None) -> dict:
    """v0.2's plan and mirror with English acceptance rows (the mirror's from ``zh_rows``).

    Args:
        rows: English acceptance rows, or None for one row of empty cells.
        doc_version: Both headers' version.
        status: The English header's status, or None for the draft; the mirror's is derived.
        updated: Both headers' date.
        log: English change-log rows after the first draft.
        log_zh: Chinese change-log rows after the first draft.
        zh: Chinese acceptance rows, or None for ``zh_rows(rows)``.
        scenarios: ``(English rows, Chinese rows)`` of section 2, or None.

    Returns:
        Paths mapped to text.
    """
    zh_status = None
    if status is not None:
        zh_status = re.sub(r"Accepted by Troy on (\S+)", r"Troy 已于 \1 验收", status)
    zh_acceptance = zh if zh is not None else (zh_rows(rows) if rows is not None else None)
    en_scenarios, zh_scenarios = scenarios if scenarios is not None else (None, None)
    return {EN2: plan2_text("en", doc_version, status, updated, rows, log, en_scenarios),
            ZH2: plan2_text("zh-CN", doc_version, zh_status, updated, zh_acceptance, log_zh,
                            zh_scenarios)}


NOT_RUN2 = f"Accepted as {TAG2}; not run: v0.2-S17, v0.2-S18, v0.2-S19"
NOT_RUN2_ZH = "已验收为 v0.2.0；没有运行：v0.2-S17、v0.2-S18、v0.2-S19"


def accepted2_pair(rows: Sequence = ((ACCEPTED_DAY, NOT_RUN2, "Fine."),),
                   zh: Optional[Sequence] = None) -> dict:
    """v0.2's plan pair after its acceptance on ``ACCEPTED_DAY`` (version 1.0) with the rows.

    The change log has the acceptance's row, and one row a minor step up for each later row
    (a device test) of the record.
    """
    log = [("1.0", ACCEPTED_DAY, f"Accepted by Troy as {TAG2}.")]
    log_zh = [("1.0", ACCEPTED_DAY, f"Troy 验收为 {TAG2}。")]
    for index, row in enumerate(rows[1:], start=1):
        log.append((f"1.{index}", row[0], f"Device test of {TAG2} by Troy."))
        log_zh.append((f"1.{index}", row[0], f"Troy 完成了 {TAG2} 的设备测试。"))
    zh_acceptance = zh if zh is not None else [
        (d, zh_result(r), "很好。" if n == "Fine." else ("无" if n == "None" else n))
        for d, r, n in rows]
    return plan2_pair(list(rows), f"1.{len(rows) - 1}" if len(rows) > 1 else "1.0",
                      f"Accepted by Troy on {ACCEPTED_DAY}", rows[-1][0], log, log_zh,
                      zh=zh_acceptance)


def s8_files(plan: Optional[Mapping] = None, requirements: Optional[Mapping] = None) -> dict:
    """The base commit's files: ``base_files`` with the fixture's requirements and v0.2 plan."""
    files = base_files(FEATURES)
    files.update(requirements if requirements is not None else requirements_pair())
    files.update(plan if plan is not None else plan2_pair())
    return files


# --------------------------------------------------------- running

@dataclass
class AcceptRun:
    """One ``accept-version`` run in its own clone.

    Attributes:
        out: The outcome.
        before: Each watched path mapped to its bytes before the run, or False when missing.
        after: The same after the run.
        project: The clone.
    """

    out: Outcome
    before: dict
    after: dict
    project: Project


def snapshot(project: Project, paths: Sequence[str] = WATCHED) -> dict:
    """Each path mapped to its working-tree bytes, or False when it is missing."""
    return {rel: project.exists(rel) and project.read_bytes(rel) for rel in paths}


def accept_run(args: Sequence[str], files: Optional[Mapping] = None,
               en: Optional[str] = "Fine.\n", zh: Optional[str] = "很好。\n",
               base: Optional[Mapping] = None, watched: Sequence[str] = WATCHED) -> AcceptRun:
    """Clones a project, writes the files, and runs ``accept-version`` with the notes.

    Args:
        args: The options after ``accept-version``, without the notes options.
        files: Working-tree files to write before the run (bytes or text; None deletes).
        en: The English notes file's text, or None to leave ``--notes-file`` out.
        zh: The Chinese notes file's text, or None to leave ``--notes-zh-file`` out.
        base: The base commit's files, or None for ``s8_files()``.
        watched: The paths whose bytes are kept before and after.

    Returns:
        The run.
    """
    project = Project([base_step(base if base is not None else s8_files())])
    for rel, content in (files or {}).items():
        if content is None:
            project.remove(rel)
        else:
            project.write(rel, content)
    before = snapshot(project, watched)
    notes = []
    for option, text, name in (("--notes-file", en, "notes.txt"),
                               ("--notes-zh-file", zh, "notes.zh-CN.txt")):
        if text is not None:
            path = project.tmp / name
            path.write_bytes(text.encode("utf-8"))
            notes += [option, str(path)]
    out = project.run("accept-version", *args, *notes)
    return AcceptRun(out, before, snapshot(project, watched), project)


def accept_runs(cases: Mapping[str, Mapping]) -> dict:
    """Runs ``accept_run`` for each case side by side.

    Args:
        cases: A name mapped to ``accept_run``'s keyword arguments.

    Returns:
        Each name mapped to its ``AcceptRun``.
    """
    names = list(cases)
    return dict(zip(names, parallel(lambda n: accept_run(**cases[n]), names)))


def texts(run: AcceptRun) -> dict:
    """The watched files after the run, as text (False when missing)."""
    return {rel: data and data.decode("utf-8") for rel, data in run.after.items()}


# ------------------------------------------------------ v0.1 on main

V1_EN = "docs/versions/v0.1/test-plan.md"
V1_ZH = "docs/versions/v0.1/test-plan.zh-CN.md"
NOT_RUN1 = f"Accepted as {TAG}; not run: v0.1-S04, v0.1-S05"


def v01_plan(rows: Optional[Sequence] = None, zh: Optional[Sequence] = None) -> dict:
    """v0.1's plan pair of ``issues_helpers.plan_pair`` with the acceptance rows given.

    Args:
        rows: English acceptance rows ``(Date, Result, notes)``, or None for an empty record.
        zh: Chinese rows, or None for ``zh_rows(rows)``.

    Returns:
        Paths mapped to text.
    """
    zh_acceptance = zh if zh is not None else (zh_rows(rows) if rows is not None else None)
    return {V1_EN: version_plan_text("v0.1", ["F01", "F02"], "en", scenarios=EN_SCENARIOS,
                                     perf=EN_PERF, devices=EN_DEVICES,
                                     acceptance=list(rows) if rows is not None else None),
            V1_ZH: version_plan_text("v0.1", ["F01", "F02"], "zh-CN", scenarios=ZH_SCENARIOS,
                                     perf=ZH_PERF, devices=ZH_DEVICES,
                                     acceptance=zh_acceptance)}


def released(rows: Sequence, zh: Optional[Sequence] = None, extra: Sequence = ()) -> list:
    """``issues_helpers.release_steps`` (v0.1 accepted and tested) and the release commit of
    v0.1.0 whose plan holds the acceptance rows, then the extra steps."""
    return release_steps() + [release_step(TAG, v01_plan(rows, zh))] + list(extra)


def patched_release(rows: Sequence, patch_rows: Sequence = ()) -> list:
    """v0.1.0 released with ``rows``, bugs B14 and B9 fixed, then v0.1.1 released with the
    plan's record ``rows`` plus ``patch_rows``."""
    fixes = [bug_step(bug, kind, f"Bug {bug}") for bug in ("B14", "B9")
             for kind in ("test", "fix")]
    return released(rows, extra=fixes + [release_step("v0.1.1",
                                                      v01_plan(list(rows) + list(patch_rows)),
                                                      tags=[TAG, "v0.1.1"])])


def device_row(day: str, ran: Sequence[str], left: Sequence[str] = (), tag: str = TAG) -> tuple:
    """An English device-test row of the acceptance record (contract 3)."""
    text = f"Device test of {tag}: ran {', '.join(ran)}"
    if left:
        text += f"; not run: {', '.join(left)}"
    return (day, text, "None")


# ------------------------------------------- the closing comments (6.4)

CLOSED_HEADING = "Device test closed: v0.1.0"
RECORDED_HEADING = "Device test recorded: v0.1.0"


def closed_body(ids: Sequence[str], tag: str = TAG) -> str:
    """The exact ``Device test closed:`` comment for the not-run IDs (contract 6.4)."""
    return (f"Device test closed: {tag}\n\n"
            f"你验收了 {tag}，没有运行这些场景：{'、'.join(ids)}。这个版本的功能保留原来的状态，"
            "直到之后的设备测试让这些场景都通过。想测的时候，告诉 troy-mode："
            f"“在我的设备上测试 {tag}”。\n\n"
            f"You accepted {tag} without running these scenarios: {', '.join(ids)}. The "
            "version's features keep their statuses until a later device test passes them. To "
            f"test them, tell troy-mode \"test {tag} on my devices\".")


def recorded_body(ids: Sequence[str], tag: str = TAG) -> str:
    """The exact ``Device test recorded:`` comment for the marked IDs (contract 6.4)."""
    return (f"Device test recorded: {tag}\n\n"
            f"你在设备上测完了 {tag} 没有运行的场景：{'、'.join(ids)}。版本测试方案的验收记录写下了这次测试，"
            "这个版本的功能现在是“在 Troy 的设备上可用”。\n\n"
            f"You tested the scenarios that {tag} left unrun: {', '.join(ids)}. The version test "
            "plan's acceptance record holds this test, and the version's features are now "
            "\"Usable on Troy's devices\".")


def body_text(data: bytes) -> str:
    """A comment body file's text with LF endings and no trailing newline."""
    return data.decode("utf-8").replace("\r\n", "\n").strip("\n")


