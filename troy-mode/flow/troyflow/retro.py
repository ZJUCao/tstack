"""retro: the evidence for a version's retrospective, grouped (F08 design 7, D76).

It reads the PRs merged since the previous version's tag, F07's comments on
them, the bugs fixed in that time, and the hooks.log lines, and groups the
findings by the rule ID or checklist item each one names. A group seen in two
or more PRs is a repeated problem. It changes nothing.

F07 D261 to D263 add each commit that failed CI in the author's files with no
attempt comment counting it, in its role's attempt group (ci.py).

F18 adds the waits by ID with how long each waited, the waits without a
listed ID, the rulings at round 3, the premise attempts, and Troy's
overturns (F18 design 4.2 and 8). A wait's hours end at the comment that
ends it in status, such as the answer from Troy (tstack #145, D301).

tstack #146 adds the version's follow-ups, opened, closed, dropped, taken over,
and open, and the lines that defer work in free words outside a block; a
review's findings stop at its block (R25, F07 design 6.7).

tstack #150 adds the tag's acceptance row with the scenarios of Troy's not run,
and every version's scenarios still not run on Troy's devices (R29, F08 design
7).

F17 D166 adds --digest, which also writes a digest of the version's sessions
for `reflect` in the common git folder, and never posts it (F17 design 8.2).
"""

import datetime
import json
import os
import re
from pathlib import Path
from types import SimpleNamespace

from . import ci, digest, followups, github, issuedata, stops, teams, waits
from . import repo as git
from .errors import FlowError
from .nextstep import title_task
from .repo import MAIN, Repo
from .requirements import parse_features
from .stages import feature_stage, parse_subject, plain
from .versions import is_patch, parse_plan, parse_tag, plan_path, release_tag, versions_of

RULE_ID = re.compile(r"\b([RP]\d{2})\b")
FINDING = re.compile(r"^\s*\d+[.)]\s+(.+)$")
_MARKER = re.compile(r"^(?:\*\*|\*|\[(?:non-)?blocking\]|\((?:non-)?blocking\)|"
                     r"(?:non-)?blocking:)\s*", re.IGNORECASE)
_ITEM = re.compile(r"[A-Za-z][A-Za-z0-9 -]*")
_TIME = "%Y-%m-%dT%H:%M:%SZ"


def check_tag(tag: str) -> str:
    """Checks --tag: vMAJOR.MINOR.PATCH.

    Raises:
        FlowError: It is not of that form.
    """
    if parse_tag(tag) is None:
        raise FlowError(f"--tag {tag!r} is not a tag of the form vMAJOR.MINOR.PATCH")
    return tag


def finding_key(text: str) -> tuple[str, str] | None:
    """The group of one review finding: its first rule ID, or its checklist item.

    Returns:
        (key, kind), kind "rule" or "item", or None when the finding names neither.
    """
    rule = RULE_ID.search(text)
    if rule:
        return rule.group(1), "rule"
    rest = text.strip()
    while True:
        stripped = _MARKER.sub("", rest, count=1)
        if stripped == rest:
            break
        rest = stripped
    if ":" not in rest:
        return None
    label = rest.split(":", 1)[0].replace("*", "").replace("`", "").strip()
    words = label.split()
    if not 1 <= len(words) <= 4 or not _ITEM.fullmatch(label):
        return None
    return " ".join(words).lower(), "item"


def comment_entries(body: str) -> tuple[list[dict], list[str]]:
    """Reads one comment's evidence.

    Returns:
        Entries with key, kind, and text, and the findings that name no group.
        Troy's comments, and F07's other comments, give nothing.
    """
    lines = (body or "").strip().split("\n")
    first = lines[0].strip() if lines else ""
    rest = [line.rstrip("\r") for line in lines[1:]]
    review = github.REVIEW.match(first)
    if review and review.group(3) == "changes-requested":
        entries, loose = [], []
        for text in review_findings(body):
            key = finding_key(text)
            if key:
                entries.append({"key": key[0], "kind": key[1], "text": text})
            else:
                loose.append(text)
        return entries, loose
    attempt = github.ATTEMPT.match(first)
    if attempt:
        text = "\n".join(rest).strip()
        rules = list(dict.fromkeys(RULE_ID.findall(text)))
        if rules:
            return [{"key": r, "kind": "rule", "text": text} for r in rules], []
        return [{"key": f"{attempt.group(1)} attempt failed", "kind": "attempt",
                 "text": text}], []
    if github.ESCALATION.match(first):
        return [{"key": first, "kind": "escalation", "text": "\n".join(rest).strip()}], []
    return [], []


def review_findings(body: str) -> list[str]:
    """The findings of a review comment that requested changes, up to its block (R25)."""
    lines = (body or "").strip().split("\n")
    review = github.REVIEW.match(lines[0].strip()) if lines else None
    if not review or review.group(3) != "changes-requested":
        return []
    rest = [line.rstrip("\r") for line in lines[1:]]
    return [m.group(1).strip() for m in (FINDING.match(line) for line in followups.split(rest)[0])
            if m]


def _range(state_log: list[tuple[str, str]], tag: str) -> tuple[list[tuple[str, str]],
                                                                str | None, str | None]:
    """The commits of the tag's range, the previous version's tag, and its commit."""
    commits = [(i, sha, release_tag(plain(s))) for i, (sha, s) in enumerate(state_log)]
    commits = [c for c in commits if c[2] and parse_tag(c[2])]
    own = next((c for c in commits if c[2] == tag), None)
    if own is None:
        raise LookupError(tag)
    previous = next((c for c in commits if c[0] > own[0] and not is_patch(c[2])), None)
    end = previous[0] if previous else len(state_log)
    return (state_log[own[0]:end], previous[2] if previous else None,
            previous[1] if previous else None)


def _commit_time(repo: Repo, sha: str) -> datetime.datetime:
    """The committer time of a commit, in UTC."""
    text = git.git(repo, "show", "-s", "--format=%cI", sha).strip()
    return datetime.datetime.fromisoformat(text).astimezone(datetime.timezone.utc)


def _logs(repo: Repo) -> list[Path]:
    """The hooks.log files of every git folder of the repository, this checkout's first."""
    common = teams.common_dir(repo)
    folders = [Path(repo.git_dir), common, *sorted((common / "worktrees").glob("*"))]
    unique = list(dict.fromkeys(Path(os.path.realpath(f)) for f in folders))
    return [folder / "troy-mode" / "hooks.log" for folder in unique]


def _log_lines(path: Path) -> list[str]:
    """A log's lines, or none when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def _hooks(repo: Repo, since: datetime.datetime | None) -> list[dict]:
    """The hooks.log lines at or after a time (all without one), as parsed JSON.

    The lines come from every git folder of the repository: the common one,
    where `team end` keeps a removed team's lines, and each worktree's, the
    teams' included (F20 design 3.3). A line in two logs counts once.
    """
    lines = list(dict.fromkeys(line for path in _logs(repo) for line in _log_lines(path)))
    found = []
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if not isinstance(entry, dict) or not entry.get("rule"):
            continue
        if since is not None:
            try:
                when = datetime.datetime.strptime(str(entry.get("time", "")), _TIME).replace(
                    tzinfo=datetime.timezone.utc)
            except ValueError:
                continue
            if when < since:
                continue
        found.append(entry)
    return found


def _group(groups: dict, entry: dict, pr: dict | None, heading: str) -> None:
    """Adds one entry to its group."""
    group = groups.setdefault(entry["key"], {"key": entry["key"], "kind": entry["kind"],
                                             "prs": [], "count": 0, "evidence": []})
    group["count"] += 1
    if pr is not None and pr["number"] not in group["prs"]:
        group["prs"].append(pr["number"])
    group["evidence"].append({"pr": pr["number"] if pr else None,
                              "url": pr.get("url") if pr else None,
                              "heading": heading, "text": entry["text"]})


def _sorted_groups(groups: dict) -> list[dict]:
    """Sorts groups: repeated first, then more PRs, then a higher count, then the key."""
    for group in groups.values():
        group["prs"].sort()
        many = group["count"] if group["kind"] == "hooks" else len(group["prs"])
        group["repeated"] = many >= 2
    return sorted(groups.values(), key=lambda g: (not g["repeated"], -len(g["prs"]),
                                                  -g["count"], g["key"]))


def run_retro(args) -> tuple[dict, int]:
    """Gathers and groups the evidence for a version's retrospective.

    Args:
        args: Parsed options: tag, repo, and with F17 D166 digest and transcripts.

    Returns:
        The report and the exit code: 1 when the tag has no release commit on
        origin/main, and then no digest is written.

    Raises:
        FlowError: --transcripts without --digest.
    """
    tag = check_tag(args.tag)
    wanted = bool(getattr(args, "digest", False))
    if getattr(args, "transcripts", None) and not wanted:
        raise FlowError("--transcripts needs --digest")
    repo = git.need_repo(args.repo)
    report = {"command": "retro", "ok": False, "notes": [], "problems": [], "tag": tag}
    log = git.log(repo, MAIN) if git.commit_of(repo, MAIN) else []
    try:
        commits, previous, previous_sha = _range(log, tag)
    except LookupError:
        report["problems"] = [f"{tag} has no [docs] Release {tag} commit on origin/main."]
        return report, 1
    shas = {sha for sha, _ in commits}
    subjects = {plain(s) for _, s in commits}
    prs, merged = [], {}
    for pr in github.merged_prs(repo):
        merge = pr.get("mergeCommit") if isinstance(pr.get("mergeCommit"), dict) else None
        oid = str(merge.get("oid")) if merge else None
        if (oid and oid in shas) or (not oid and plain(str(pr.get("title") or "")) in subjects):
            prs.append({"number": int(pr.get("number", 0)), "title": pr.get("title"),
                        "url": pr.get("url")})
            merged[int(pr.get("number", 0))] = pr
    prs.sort(key=lambda p: p["number"])
    groups: dict = {}
    loose = []
    runs = _ci_runs(repo, [merged[p["number"]] for p in prs], report["notes"]) if prs else None
    ci_attempts, ci_other = [], []
    found = {"waits": [], "rulings": [], "premise_attempts": []}
    deferrals, findings = [], []
    for pr in prs:
        timed = github.timed_comments(repo, pr["number"])
        for moment, body in timed:
            heading = github.heading(body)
            findings += [{"pr": pr["number"], "time": moment, "heading": heading, "text": text}
                         for text in review_findings(body)]
            deferrals += [{"pr": pr["number"], "url": pr.get("url"), "heading": heading,
                           "line": line} for line in followups.deferrals(body)]
            entries, unkeyed = comment_entries(body)
            for entry in entries:
                _group(groups, entry, pr, heading)
            loose += [{"pr": pr["number"], "heading": heading, "text": t} for t in unkeyed]
        _stops(pr, merged[pr["number"]], timed, found)
        if runs is not None:
            _ci_evidence(repo, pr, merged[pr["number"]], runs, timed, groups,
                         (ci_attempts, ci_other), report["notes"])
    since = _commit_time(repo, previous_sha) if previous_sha else None
    issues = issuedata.read_issues(repo)
    follow_ups = _follow_ups(repo, issues, since, _commit_time(repo, commits[0][0]),
                             report["notes"])
    for line in _hooks(repo, since):
        _group(groups, {"key": f"hooks.log: {line['rule']}", "kind": "hooks",
                        "text": json.dumps(line, ensure_ascii=False)}, None, "hooks.log")
    ordered = _sorted_groups(groups)
    report.update(ok=True, previous=previous, prs=prs, groups=ordered,
                  repeated=[g["key"] for g in ordered if g["repeated"]], ungrouped=loose,
                  bugs=_bugs(repo, [s for _, s in commits]), ci_attempts=ci_attempts,
                  ci_other=ci_other, **_wait_totals(found["waits"]),
                  rulings=found["rulings"], premise_attempts=found["premise_attempts"],
                  overturns=_overturns(issues, prs, report["notes"]), follow_ups=follow_ups,
                  deferrals=deferrals, **_acceptance(repo, tag))
    if wanted:
        window = (since, _commit_time(repo, commits[0][0]))
        text, entry = digest.build(repo, tag, window, args.transcripts, findings,
                                   found["waits"])
        folder = teams.common_dir(repo) / "troy-mode" / "retro"
        report["digest"] = {"path": str(folder / f"{tag}.md"),
                            "report_path": str(folder / f"{tag}.json"), **entry}
        digest.write(folder, tag, text, json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    return report, 0


def _acceptance(repo: Repo, tag: str) -> dict:
    """The tag's acceptance row and every version's scenarios still not run (R29).

    Returns:
        `acceptance`: the row's tag, date, and scenarios not run, or None; and
        `pending`: each version whose plan on origin/main has scenarios not run.
    """
    features = parse_features(git.read(repo, MAIN, "docs/requirements.md"))
    plans = {version: parse_plan(git.read(repo, MAIN, plan_path(version)))
             for version in versions_of(features)}
    own = plans.get(parse_tag(tag)[0])
    row = next((r for r in own.rows if r["kind"] == "accepted" and r["tag"] == tag),
               None) if own is not None else None
    acceptance = ({"tag": tag, "date": row["date"], "not_run": list(row["not_run"])}
                  if row else None)
    pending = [{"version": version, "not_run": list(plan.not_run)}
               for version, plan in plans.items() if plan is not None and plan.not_run]
    return {"acceptance": acceptance, "pending": pending}


def _follow_ups(repo: Repo, issues, since, until, notes: list[str]) -> dict | None:
    """The version's follow-ups, or None with a note when they cannot be read (F07 6.7)."""
    try:
        prs = issuedata.read_prs(repo) if issues.readable else None
    except FlowError as exc:
        notes.append(f"The PRs could not be read ({exc}); follow-ups are not listed.")
        return None
    ledger = followups.read(repo, issues, prs)
    if ledger.error:
        notes.append(f"The follow-ups could not be read ({ledger.error}); they are not listed.")
        return None
    return followups.retro_part(ledger.items, since, until)


def _hours(start: str, end: str | None) -> float | None:
    """The hours from one of gh's times to another, rounded to 2 places, or None."""
    begin, finish = ci.when(start), ci.when(end) if end else None
    if begin is None or finish is None:
        return None
    return round((finish - begin).total_seconds() / 3600, 2)


def _stops(pr: dict, merged: dict, timed: list[tuple[str, str]], found: dict) -> None:
    """Adds one merged PR's waits, rulings, and premise attempt (F18 design 8).

    A wait ends where status ends it: at the next comment that is not a note
    for a later feature or a follow-up record, Troy's or troy-mode's, the
    answer from Troy included (D301), else at the merge.
    """
    attempts = []
    for index, (moment, body) in enumerate(timed):
        wait = waits.wait_of(body)
        if wait is not None:
            end = next((when for when, later in timed[index + 1:]
                        if not github.is_aside(later)),
                       merged.get("mergedAt"))
            found["waits"].append({"wait": wait, "pr": pr["number"], "url": pr.get("url"),
                                   "heading": github.heading(body), "hours": _hours(moment, end),
                                   "time": moment})
        ruling = github.read_ruling(body)
        if ruling:
            found["rulings"].append({"pr": pr["number"], "url": pr.get("url"), **ruling})
        number = github.attempt_number(body)
        if number:
            attempts.append((index, number, body))
    third = next((index for index, number, _ in attempts if number == 3), None)
    if third is None:
        return
    fourth = next((body for _, number, body in attempts if number >= 4), None)
    escalation = next((body for index, (_, body) in enumerate(timed)
                       if index > third and github.ESCALATION.match(github.heading(body))), None)
    lines = _premise_lines(fourth or escalation or "")
    found["premise_attempts"].append({
        "pr": pr["number"], "url": pr.get("url"),
        "role": github.ATTEMPT.match(github.heading(attempts[0][2])).group(1),
        "outcome": "escalated" if fourth or escalation else "fixed", **lines})


def _premise_lines(body: str) -> dict:
    """The texts after Premise:, Check:, and Result: in a comment, each None when missing."""
    found = {"premise": None, "check": None, "result": None}
    for line in body.replace("\r\n", "\n").split("\n"):
        word, sep, rest = line.strip().partition(":")
        key = word.strip().lower()
        if sep and key in found and found[key] is None and rest.strip():
            found[key] = rest.strip()
    return found


def _wait_totals(entries: list[dict]) -> dict:
    """The waits by listed ID, with count, hours, and PRs, and the unlisted ones."""
    totals: dict = {}
    for entry in entries:
        if entry["wait"] == waits.UNLISTED:
            continue
        total = totals.setdefault(entry["wait"], {"count": 0, "hours": 0.0, "prs": []})
        total["count"] += 1
        total["hours"] = round(total["hours"] + (entry["hours"] or 0.0), 2)
        if entry["pr"] not in total["prs"]:
            total["prs"].append(entry["pr"])
    for total in totals.values():
        total["prs"].sort()
    ordered = {key: totals[key] for key in waits.WAITS if key in totals}
    unlisted = [{key: entry[key] for key in ("pr", "url", "heading", "hours")}
                for entry in entries if entry["wait"] == waits.UNLISTED]
    return {"waits": ordered, "unlisted": unlisted}


def _overturns(issues, prs: list[dict], notes: list[str]) -> list[dict]:
    """Troy's overturns on the progress issues of the features the range's stage PRs built."""
    features = {found[0] for found in (feature_stage(str(pr.get("title") or "")) for pr in prs)
                if found}
    if not features:
        return []
    if not issues.readable:
        notes.append(f"The issues could not be read ({issues.error or issuedata.TURNED_OFF}); "
                     "overturns are not listed.")
        return []
    return [entry for entry in stops.overturns(SimpleNamespace(issues=issues))
            if entry["item"] in features]


def _ci_runs(repo: Repo, prs: list[dict], notes: list[str]) -> list[dict] | None:
    """Lists the CI runs of the range's PRs in one call (F07 design 8.5), or None.

    The call starts from the day the oldest PR opened. When gh cannot list the
    runs, retro counts attempts from the comments only and says so.
    """
    opened = [moment for moment in (ci.when(p.get("createdAt")) for p in prs
                                    if p.get("createdAt")) if moment is not None]
    try:
        runs = ci.version_runs(repo, min(opened) if opened else None)
    except FlowError as exc:
        notes.append(f"The CI runs could not be read ({exc}); attempts count the comments "
                     "only.")
        return None
    if len(runs) >= ci.VERSION_LIMIT:
        notes.append(f"gh listed {ci.VERSION_LIMIT:,} CI runs, its limit; attempts from older "
                     "runs may be missing.")
    return runs


def _ci_evidence(repo: Repo, pr: dict, merged: dict, runs: list[dict],
                 timed: list[tuple[str, str]], groups: dict, found: tuple[list, list],
                 notes: list[str]) -> None:
    """Adds one PR's CI failures that no comment counts (F07 D261 to D263).

    An author failure joins its role's attempt group and ci_attempts; a
    failure outside the author's files goes to ci_other only.
    """
    try:
        counted = ci.pr_count(repo, merged, runs, timed)
    except FlowError as exc:
        notes.append(f"The CI runs of PR #{pr['number']} could not be read ({exc}); its "
                     "attempts count the comments only.")
        return
    role = ci.role_of(title_task(str(pr.get("title") or ""))[0])
    for failure in counted.failures:
        item = {"pr": pr["number"], "url": pr.get("url"), "commit": failure.commit,
                "runs": failure.runs, "steps": failure.steps}
        if not failure.author:
            found[1].append(item)
        elif not failure.counted:
            found[0].append({**item, "role": role})
            _group(groups, {"key": f"{role} attempt failed", "kind": "attempt",
                            "text": "; ".join(failure.steps)}, pr, f"CI: {failure.commit[:7]}")


def _bugs(repo: Repo, subjects: list[str]) -> list[dict]:
    """The bugs fixed in the range, oldest first, each with its issue."""
    found = []
    for subject in reversed(subjects):
        parsed = parse_subject(subject)
        if not parsed or parsed.kind != "fix" or not (parsed.id or "").startswith("B"):
            continue
        if any(b["id"] == parsed.id for b in found):
            continue
        number = int(parsed.id[1:])
        issue = github.issue(repo, number)
        found.append({"id": parsed.id, "issue": number, "summary": parsed.summary,
                      "title": issue.get("title"), "url": issue.get("url")})
    return found
