"""Command-line interface: options, the commands, and the report (F07, F08, F09 3.1, F12 5.1).

F07 D204 adds wait-checks, the wait for a pushed head's CI checks before a merge.
F07 D264 to D267 add costs, a feature's or a version's role runs and their cost.
F20 adds team start and team end, a feature team's worktree.
tstack #67 adds note, a note for a later feature (F07 design 6.6).
F18 adds status --wait and brief --premise (F18 design 4.2 and 6).
tstack #146 adds the follow-ups to status's and note's text (R25, F07 design 6.7).
tstack #149 adds raise-version, the change of a release's [version] PR (R28, F08 design 5.1).
tstack #150 adds accept-version's --not-run, --notes-zh-file, --device-test, and --ran, and
issues --later-device-test (R29, F08 design 5.10, F15 design 6.6).
F17 D166 adds retro's --digest and --transcripts, the digest of the version's sessions.
"""

import argparse
import json
import sys

from troycheck.gitio import GitError

from . import acceptversion, approve, brief, costs, issuesync, raiseversion, realreport, \
    realrun, mergecheck, notecmd, releasetest, retro, rulerow, runs, series, skips, status, \
    teams, textcheck, waitchecks
from . import plan as batchplan
from .errors import FlowError

EXIT_ERROR = 2


class _Parser(argparse.ArgumentParser):
    """An argument parser that raises FlowError in place of exiting, so errors go one way."""

    def error(self, message: str):
        """Raises FlowError with argparse's message."""
        raise FlowError(message)


def _positive(text: str) -> int:
    """Parses --round: a whole number of 1 or more."""
    if not text.isdigit() or int(text) < 1:
        raise argparse.ArgumentTypeError(f"{text!r} is not a whole number of 1 or more")
    return int(text)


def _seconds(text: str) -> float:
    """Parses a time option: a number of seconds, 0 or more."""
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a number of seconds") from None
    if not value >= 0 or value == float("inf"):
        raise argparse.ArgumentTypeError(f"{text!r} is not a number of seconds, 0 or more")
    return value


def _common(parser: argparse.ArgumentParser) -> None:
    """Adds --repo and --json."""
    parser.add_argument("--repo", help="the project folder (default: the current folder)")
    parser.add_argument("--json", action="store_true", help="print the JSON report")


def build_parser() -> argparse.ArgumentParser:
    """Builds the parser for F07's commands, F08's five with R28's raise-version, F09's two,
    and F12's one."""
    parser = _Parser(prog="troy_flow.py", description="troy-mode's flow engine.")
    sub = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)
    cmd = sub.add_parser("status", help="the state, the next action, and the progress file")
    cmd.add_argument("--write-progress", action="store_true")
    cmd.add_argument("--waiting", help="what waits on Troy; an empty text clears it")
    cmd.add_argument("--wait", help="the wait's ID, W1 to W11, with --waiting (F18)")
    cmd.add_argument("--note", action="append", help="a note for the progress file")
    cmd.add_argument("--spot-evidence", action="store_true",
                     help="also give E1 to E3 for spot checks (F18 design 7.3)")
    cmd = sub.add_parser("brief", help="the brief for one role run")
    cmd.add_argument("--task", required=True)
    cmd.add_argument("--item")
    cmd.add_argument("--title", help="the PR title, for a bug PR, a side PR, or a redo")
    cmd.add_argument("--round", type=_positive)
    cmd.add_argument("--input-file")
    cmd.add_argument("--premise", action="store_true",
                     help="an author's fourth attempt, which tests the premise first (F18)")
    cmd = sub.add_parser("snapshot", help="record the state before a role run")
    cmd.add_argument("--role", action="append", required=True, choices=runs.ROLES)
    cmd = sub.add_parser("check-run", help="check a role run against its snapshot")
    cmd.add_argument("--run", required=True)
    cmd.add_argument("--allow-dependency", action="append")
    cmd = sub.add_parser("approve", help="record Troy's approval in a document's header")
    cmd.add_argument("--doc", required=True)
    cmd.add_argument("--date")
    cmd = sub.add_parser("check-text", help="check a PR comment for attribution (R19)")
    cmd.add_argument("--file", required=True)
    cmd = sub.add_parser("check-skips", help="local failures that are only skipped tests (D69)")
    cmd.add_argument("--report", required=True, help="troy-check code's JSON report")
    cmd.add_argument("--junit", action="append", required=True, help="a JUnit XML file")
    sub.add_parser("series", help="plan the series lock after a dependency change (D66)")
    cmd = sub.add_parser("release-test", help="the release test's report and comment (F08)")
    cmd.add_argument("--version", required=True, help="the version, for example v0.1")
    cmd.add_argument("--junit", action="append", required=True, help="a JUnit XML file")
    cmd.add_argument("--real-run", help="the JSON report of real-run --all (F12)")
    cmd = sub.add_parser("accept-version", help="record Troy's acceptance of a version (F08)")
    cmd.add_argument("--tag", required=True, help="the tag, for example v0.1.0")
    cmd.add_argument("--notes-file", required=True, help="Troy's notes in English")
    cmd.add_argument("--notes-zh-file", required=True, help="Troy's notes in Chinese (R29)")
    cmd.add_argument("--not-run", help="the IDs of Troy's scenarios not run, or none (R29)")
    cmd.add_argument("--device-test", action="store_true",
                     help="record a later device test of the version (R29)")
    cmd.add_argument("--ran", help="with --device-test: the scenarios Troy ran (R29)")
    cmd.add_argument("--date")
    cmd = sub.add_parser("raise-version", help="raise the version files to a tag (R28)")
    cmd.add_argument("--tag", required=True, help="the tag, for example v0.2.0")
    cmd = sub.add_parser("release-notes", help="write the tag's changelog section (F08)")
    cmd.add_argument("--tag", required=True)
    cmd.add_argument("--out", required=True)
    cmd = sub.add_parser("retro", help="gather the evidence for a retrospective (F08)")
    cmd.add_argument("--tag", required=True)
    cmd.add_argument("--digest", action="store_true",
                     help="also write the digest of the version's sessions (F17 D166)")
    cmd.add_argument("--transcripts", action="append",
                     help="with --digest: a transcript folder to read instead of this project's")
    sub.add_parser("rule-id", help="the next free P ID, the P rules, and their baselines (F09)")
    cmd = sub.add_parser("rule-row", help="write one P row into the rules table (F09)")
    cmd.add_argument("--id", required=True, help="the P ID, for example P01")
    cmd.add_argument("--rule-file", required=True, help="the row's cells and change-log text")
    cmd.add_argument("--retire", action="store_true", help="retire the rule")
    cmd.add_argument("--date")
    cmd = sub.add_parser("real-run", help="run the prototypes on the real program (F12)")
    which = cmd.add_mutually_exclusive_group(required=True)
    which.add_argument("--item", help="the feature being accepted")
    which.add_argument("--all", action="store_true", help="every accepted feature (release)")
    cmd.add_argument("--keep", action="store_true", help="keep the scratch folder")
    cmd = sub.add_parser("wait-checks", help="wait for every CI check of a PR's head (D204)")
    cmd.add_argument("--pr", required=True, help="the PR number")
    cmd.add_argument("--sha", required=True, help="the full commit ID that was pushed")
    cmd.add_argument("--timeout", type=_seconds, help="seconds to wait at most (540)")
    cmd.add_argument("--interval", type=_seconds, help="seconds between reads (15)")
    cmd.add_argument("--settle", type=_seconds, help="seconds a pass must hold (30)")
    cmd = sub.add_parser("issues", help="the changes to troy-mode's issues (F15)")
    cmd.add_argument("--device-test-scenarios",
                     help="a patch release's scenarios for its checklist, separated by commas")
    cmd.add_argument("--later-device-test", metavar="TAG",
                     help="on Troy's request: the checklist of the scenarios TAG left unrun (R29)")
    cmd = sub.add_parser("costs", help="a feature's or a version's role runs and cost (D264)")
    cmd.add_argument("--item", help="the feature, bug, or other item, for example F04")
    cmd.add_argument("--tag", help="the version's tag, for example v0.1.0")
    cmd.add_argument("--until", help="count up to this ISO 8601 time instead")
    cmd.add_argument("--transcripts", action="append",
                     help="a transcript folder to read instead of this project's")
    cmd = sub.add_parser("team", help="a feature team's worktree (F20)")
    cmd.add_argument("action", choices=("start", "end"))
    cmd.add_argument("--item", required=True, help="the feature, for example F08")
    cmd = sub.add_parser("plan", help="keep the Architect's batch plan (F20 AR7)")
    cmd.add_argument("--report", required=True, help="the file with AR7's report")
    cmd = sub.add_parser("merge-check", help="whether a team's PR may merge now (F20, R24)")
    cmd.add_argument("--rebased-from", help="the PR's head commit before the rebase")
    cmd.add_argument("--conflicts", nargs="+", help="the paths a rebase stopped on")
    cmd = sub.add_parser("note", help="a note for a later feature, for a progress issue (F07)")
    cmd.add_argument("--for", dest="for_id", required=True, help="the feature, for example F12")
    cmd.add_argument("--from", dest="source", required=True,
                     help='where it comes from, such as "#57, Code Reviewer, round 1"; a '
                          'follow-up ID first, such as "#57.2, ...", takes it over (R25)')
    cmd.add_argument("--file", required=True, help="the file with the note's text")
    for name in ("status", "brief", "snapshot", "check-run", "approve", "check-text",
                 "check-skips", "series", "release-test", "accept-version", "raise-version",
                 "release-notes",
                 "retro", "rule-id", "rule-row", "real-run", "issues", "wait-checks", "costs",
                 "team", "plan", "merge-check", "note"):
        _common(sub.choices[name])
    return parser


def _text(report: dict) -> str:
    """Renders a report as text for a person."""
    if report["command"] == "brief" and report.get("ok"):
        agent = ", ".join(f"{k}={v}" for k, v in report["agent"].items())
        return f"Agent: {agent}\n\n{report['prompt']}"
    lines = [f"troy-flow {report['command']}: {'ok' if report['ok'] else 'stopped'}"]
    if report["command"] == "status":
        off = (report.get("spot") or {}).get("off_due")
        lines.append(f"next      {status.action_text(report['next'], off)}")
        found = report.get("follow_ups")
        if found and not found.get("error"):
            ids = [item["id"] for item in found["open"]]
            lines.append(f"follow-ups {len(ids)} open" + (f": {', '.join(ids)}" if ids else ""))
    if report["command"] == "rule-id" and report.get("ok"):
        lines.append(f"next      {report['next_id']}")
        lines += [f"rule      {r['id']}{' (retired)' if r['retired'] else ''}: "
                  f"{len(r['baseline'])} baseline lines" for r in report["rules"]]
        if report.get("waiting_on_troy"):
            lines.append(f"waiting   {report['waiting_on_troy']}")
    if report["command"] == "real-run":
        lines.append(f"result    {realreport.result_line(report)}")
        if report.get("label"):
            lines.append(f"label     {report['label']}: {report['label_reason']}")
        if report.get("files"):
            lines.append(f"report    {report['files']['md']}")
    if report["command"] == "wait-checks":
        lines.append(f"result    {report['result']}")
    if report["command"] == "costs":
        lines.append(f"cost      {report['line']}")
    if report["command"] == "retro" and report.get("digest"):
        lines.append(f"digest    {report['digest']['path']}")
    if report["command"] == "merge-check":
        lines.append(f"result    {report['result']}")
    if report["command"] == "note" and report.get("ok"):
        lines += [f"issue     #{report['issue']}", f"post      {report['gh']}"]
        if report.get("follow_up"):
            lines.append(f"takes     {report['follow_up']}")
    if report["command"] == "raise-version":
        lines += [f"changed   {f['path']}: {f['from']} -> {f['to']}"
                  for f in report.get("files", []) if f["changed"]]
        lines.append(f"title     {report['title']}")
        lines += [f"other     {o['path']}:{o['line']} ({o['class']}, {o['to']})"
                  for o in report.get("others", [])]
    if report["command"] == "accept-version" and report.get("ok"):
        unrun = report.get("not_run", report.get("left")) or []
        lines.append(f"not run   {', '.join(unrun) or 'none'}")
        lines.append(f"statuses  {', '.join(report['statuses']) or 'unchanged'}")
    if report["command"] == "team" and report.get("worktree"):
        lines.append(f"worktree  {report['worktree']}")
    if report["command"] == "issues":
        lines += [f"label     {item['command']}" for item in report.get("labels", [])]
        lines += [f"action    {item['command']}" for item in report.get("actions", [])]
        lines += [f"skipped   {item}" for item in report.get("skipped", [])]
    for key in ("run", "stage", "stop"):
        if report.get(key):
            lines.append(f"{key:<9} {report[key]}")
    lines += [f"problem   {p if isinstance(p, str) else p.get('message')}"
              for p in report.get("problems", [])]
    lines += [f"note      {n}" for n in report.get("notes", [])]
    return "\n".join(lines) + "\n"


def _utf8_stdio() -> None:
    """Makes stdout and stderr UTF-8 whatever the console code page."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


COMMANDS = {"status": status.run_status, "brief": brief.build, "snapshot": runs.snapshot,
            "check-run": runs.check_run, "approve": approve.run_approve,
            "check-text": textcheck.run_check_text, "check-skips": skips.run_check_skips,
            "series": series.run_series, "release-test": releasetest.run_release_test,
            "accept-version": acceptversion.run_accept_version,
            "raise-version": raiseversion.run_raise_version,
            "release-notes": acceptversion.run_release_notes, "retro": retro.run_retro,
            "rule-id": rulerow.run_rule_id, "rule-row": rulerow.run_rule_row,
            "real-run": realrun.run_real_run, "issues": issuesync.run_issues,
            "wait-checks": waitchecks.run_wait_checks, "costs": costs.run_costs,
            "team": teams.run_team, "plan": batchplan.run_plan,
            "merge-check": mergecheck.run_merge_check, "note": notecmd.run_note}


def main(argv: list[str]) -> int:
    """Runs one command.

    Args:
        argv: Command-line arguments without the program name.

    Returns:
        0 when done, 1 when a problem stops the step, and 2 when the engine
        could not run.
    """
    _utf8_stdio()
    try:
        args = build_parser().parse_args(argv)
        report, code = COMMANDS[args.command](args)
    except (FlowError, GitError, OSError) as exc:
        print(f"troy-flow: error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    if args.json:
        sys.stdout.write(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    else:
        sys.stdout.write(_text(report))
    return code
