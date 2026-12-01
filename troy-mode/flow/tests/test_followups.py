"""Follow-ups, the engine part (R25, tstack #146; F07 design 6.7, with 5.2, 6.6, 8.4, and 9; plan
after v0.2, section 4.3 and step S3 of 5.2): ``status``, the progress file, and ``note``.

Written from the design before the code exists, by an agent that has not seen the
implementation. Black-box, as F07's tests are: ``troy_flow.py`` runs as a subprocess on clones
of bare origins with the fake gh. The fake serves every PR, open, merged, and closed, with its
``body``, ``comments`` (``body``, ``createdAt``, ``url``), ``state``, ``createdAt``, and
``mergedAt``, from ``gh pr list --state all`` (``all_prs``), and the notes on progress issues
from ``gh issue list --state all`` (``all_issues``). No ``troyflow`` module is imported. The
release step and ``retro`` are tested in ``test_followups_retro.py``.

The main history: F01 accepted, F02's stage 3 open as PR #53, and the ``[docs]`` side PR #54.
Its follow-ups, by design 6.7's rules:

- #9.1 and #9.2 from a security review; #9.2 closed by the merged #49, whose ``mergedAt`` is
  missing (so it counts).
- #43.1 and #43.2 from round 1's block (a ``- `` and a ``* `` line, a blank line between),
  which ends at finding 3; a bullet after finding 3 is no follow-up. An attempt's block and
  Troy's block give none. #43.3 from round 2's bold block, #43.4 from a ruling's block, and
  #43.5 to #43.7 from a ``Follow-ups recorded:`` comment whose other lines are skipped. The
  list gives PR 43's comments newest first, so only their ``createdAt`` puts them in order.
- #44.1 from the text on a block's first line and #44.2 from the line under it; ``Outside
  this PR: None`` and an escalation's block give none.
- #43.1 is named by the open #53 and #54 and by the closed, unmerged #48: still open. #43.3 is
  named by #42, merged before it was recorded: still open. #43.2 and #44.1 are closed by the
  merged #50. #43.5 is dropped alone, #43.4 and #44.2 together, and #43.6 is taken over by a
  note for F02. A block in a comment on a progress issue gives none.
- Open: #9.1, #43.1, #43.3, and #43.7. #53's line also names #99.1 and #43.9 (unknown), #44.1
  (closed), #43.5 (dropped), and #43.6 (taken); #54's names #44.2 (dropped).

Planted bugs of plan 5.2 (step S3) caught here:

- "findings after the block read as follow-ups": ``StatusFollowUpsTests.test_open_follow_ups``
  and ``test_no_follow_up_from_other_lines``.
- "IDs counted per round instead of per PR": ``StatusFollowUpsTests.test_open_follow_ups``
  (#43.3 comes from round 2, #43.4 from the ruling, #43.5 to #43.7 from the recorded comment).
- "a closed (unmerged) PR's line closing": ``StatusFollowUpsTests.test_open_follow_ups`` (#43.1,
  named by the closed #48).
- "an open PR's line closing before merge": ``StatusFollowUpsTests.test_open_follow_ups`` and
  ``test_named_by`` (#43.1, named by the open #53 and #54).
- "dropped follow-ups listed as open": ``StatusFollowUpsTests.test_dropped_and_taken_are_not_open``.
- "a drop comment ending a wait": ``WaitTests.test_drop_or_record_does_not_end_the_wait``.

In ``test_followups_retro.py``: "the release step skipped with one open" and "a left-open line
without a reason accepted".

Run from the repository root:
python -B -m unittest discover -s troy-mode/flow/tests -p "test_followups*.py" -v
"""

import re
import unittest
from pathlib import Path
from typing import Mapping, Sequence

from flow_helpers import (
    ALL_PRS_ARGS, F01, F02, F03, LOGIN, PROGRESS, REPO_URL, SCRATCH, SETUP_TITLE, Fakes,
    FlowCase, Project, base_step, git, new_dir, parallel, pr, run_engine, stage_pr,
    stages, write_file,
)
from issues_helpers import ALL_LABELS, progress_marker, project_files
from stops_helpers import escalation

BAD_GATEWAY = "HTTP 502: Bad Gateway (https://api.github.com/graphql)"
DISABLED = "the 'ZJUCao/wordcount' repository has disabled issues"
DOCS_TITLE = "[docs] Update the F02 design"
ORIGIN_URL = "https://github.com/o/r"
NOT_ONE = "Not a follow-up"
ID = re.compile(r"^#([1-9][0-9]*)\.([1-9][0-9]*)$")


# ------------------------------------------------------------------ gh's answers

def at(day: int, hour: int, minute: int = 0) -> str:
    """A GitHub time stamp in November 2026."""
    return f"2026-11-{day:02d}T{hour:02d}:{minute:02d}:00Z"


def pr_url(number: int) -> str:
    """A PR's URL."""
    return f"{REPO_URL}/pull/{number}"


def comment_url(number: int, cid: int, kind: str = "pull") -> str:
    """A comment's ``url`` on a PR (``pull``) or an issue (``issues``)."""
    return f"{REPO_URL}/{kind}/{number}#issuecomment-{cid}"


def gh_comment(number: int, cid: int, body: str, created: str, kind: str = "pull") -> dict:
    """One comment as ``gh pr list --json comments`` or ``gh issue list`` gives it."""
    return {"author": {"login": LOGIN}, "body": body, "createdAt": created,
            "url": comment_url(number, cid, kind)}


def gh_pr(number: int, title: str, state: str = "MERGED", created: str = "", merged: str = "",
          body: str = "", found: Sequence[Mapping] = ()) -> dict:
    """One PR of ``gh pr list --state all`` with every field design 6.7 reads.

    Args:
        number: The PR number.
        title: The title.
        state: ``OPEN``, ``MERGED``, or ``CLOSED``.
        created: ``createdAt``.
        merged: ``mergedAt``, or "" for null (always null unless ``MERGED``).
        body: The description.
        found: The comments, in the order the list gives them.

    Returns:
        The entry.
    """
    return {"number": number, "title": title, "state": state, "url": pr_url(number),
            "createdAt": created, "mergedAt": (merged or None) if state == "MERGED" else None,
            "body": body, "comments": [dict(c) for c in found]}


def description(*why: str) -> str:
    """A PR description in the pull-request template's shape, with more paragraphs in Why."""
    return ("## Why\n\n" + "\n\n".join(("Do what the reviews left.",) + why)
            + "\n\n## What\n\nThe change.\n\n## Checks\n\nAll passed.\n\n"
            "## Soft-limit reason\n\nNone\n")


def gh_issue(number: int, fid: str, found: Sequence[Mapping] = (), state: str = "OPEN") -> dict:
    """A progress issue of ``gh issue list --state all``."""
    return {"number": number, "title": f"{fid} progress", "labels": [{"name": "progress"}],
            "body": progress_marker(fid) + "\nOld text.\n", "comments": [dict(c) for c in found],
            "url": f"{REPO_URL}/issues/{number}", "createdAt": f"2026-11-01T00:{number:02d}:00Z",
            "state": state, "stateReason": "COMPLETED" if state == "CLOSED" else None,
            "author": {"login": LOGIN}}


def review(role: str, number: int, result: str, *lines: str) -> str:
    """A review comment: its heading, a blank line, and the lines as given."""
    return f"{role} review, round {number}: {result}\n\n" + "\n".join(lines)


# --------------------------------------------------------------- the main history

MAIN_STEPS = [base_step(project_files((F01, F02, F03))), *stages(F01, 6), *stages(F02, 2)]
T91 = "Pin the hooks' Python version; .troy-mode/hooks/; Developer"
T92 = "Name the hooks' log file in the README; README.md; Developer"
T431 = "Check that --help writes nothing to stderr; tests/test_cli.py, F01-T32; Test Engineer"
T432 = "Name the probes of _listing.py in its doc comment; src/wordcount/_listing.py:12; Developer"
T433 = "Count the last line without a final newline; src/wordcount/f01.py:9; Developer"
T434 = "Split count() in two; src/wordcount/f01.py:3; Developer"
T435 = "Keep the totals as integers; src/wordcount/f01.py:20; Developer"
T436 = "Show the total line; src/wordcount/f01.py:30; Developer"
T437 = "Read CRLF files; src/wordcount/f01.py:40; Developer"
T441 = "Check the exit code of --version; tests/test_cli.py; Test Engineer"
T442 = "Name the fixtures; tests/conftest.py; Test Engineer"
H_SEC = "Security review, run 1: approved"
H_R1 = "Code Reviewer review, round 1: changes-requested"
H_R2 = "Code Reviewer review, round 2: approved"
H_RECORDED = "Follow-ups recorded: v0.1.0 retrospective"
SEC_9 = f"{H_SEC}\n\nFindings: None.\n\nOutside this PR:\n- {T91}\n- {T92}"
R1_43 = review("Code Reviewer", 1, "changes-requested",
               "1. R05: src/wordcount/f01.py:3, add a doc comment.",
               "2. Naming: rename count() to count_words().", "", "Outside this PR:",
               f"- {T431}", "", f"* {T432}", "3. Naming: the module name is vague.",
               f"- {NOT_ONE}: the block ended at finding 3; Developer")
ATTEMPT_43 = ("Developer attempt 1: failed\n\nruff: 2 errors\n\nOutside this PR:\n"
              f"- {NOT_ONE}: an attempt's block; Developer")
TROY_43 = f"Outside this PR:\n- {NOT_ONE}: Troy's own block; Developer"
R2_43 = review("Code Reviewer", 2, "approved", "**Outside this PR:**", f"- {T433}")
RULING_43 = ("Architect ruling, round 3: merge\n\n1. does not block: the name follows the "
             f"design.\n\nOutside this PR:\n- {T434}")
RECORDED_43 = (f"{H_RECORDED}\n\nFrom the reviews of #43 and #44:\n- {T435}\n"
               f"A line between the items.\n1. A numbered line is skipped too.\n* {T436}\n"
               f"- {T437}")
DROP_43 = "Follow-up dropped: #43.5\n\nF02's design keeps the totals as integers."
R1_44 = review("Code Reviewer", 1, "approved", f"Outside this PR: {T441}", f"- {T442}")
TM_44 = review("Test Manager", 1, "approved", "Outside this PR: None")
ESC_44 = escalation("a new dependency: requests", "W8", "Outside this PR:",
                    f"- {NOT_ONE}: an escalation's block; Developer")
DROP_46 = "Follow-up dropped: #43.4, #44.2\n\nThe F02 design takes both."
TAKE_436 = "Note for F02, from #43.6, Code Reviewer, round 1\n\nF02 shows the total line too."
ISSUE_BLOCK = review("Code Reviewer", 1, "approved", "Outside this PR:",
                     f"- {NOT_ONE}: a block on an issue; Developer")
LINE_53 = "Follow-ups: #43.1, #99.1, #43.9, #44.1, #43.5, #43.6"
LINE_54 = "Follow-ups: #43.1, #44.2"


def comments_43() -> list:
    """PR 43's comments, oldest first by ``createdAt``."""
    return [gh_comment(43, 4301, R1_43, at(3, 10)), gh_comment(43, 4302, ATTEMPT_43, at(3, 10, 30)),
            gh_comment(43, 4303, TROY_43, at(3, 11)), gh_comment(43, 4304, R2_43, at(3, 12)),
            gh_comment(43, 4305, RULING_43, at(3, 13)),
            gh_comment(43, 4306, RECORDED_43, at(3, 14)),
            gh_comment(43, 4307, DROP_43, at(3, 15))]


def main_prs() -> list:
    """Every PR of the main history, as ``gh pr list --state all`` gives them."""
    return [
        gh_pr(9, SETUP_TITLE, created=at(1, 8), merged=at(1, 10),
              found=[gh_comment(9, 901, SEC_9, at(1, 9))]),
        gh_pr(41, F01.title(1), created=at(2, 8), merged=at(2, 10)),
        gh_pr(42, F01.title(2), created=at(2, 11), merged=at(2, 12),
              body=description("Follow-ups: #43.3")),
        gh_pr(43, F01.title(3), created=at(3, 9), merged=at(3, 16),
              found=list(reversed(comments_43()))),
        gh_pr(44, F01.title(4), created=at(4, 9), merged=at(4, 12),
              found=[gh_comment(44, 4401, R1_44, at(4, 10)),
                     gh_comment(44, 4402, TM_44, at(4, 10, 30)),
                     gh_comment(44, 4403, ESC_44, at(4, 11))]),
        gh_pr(45, F01.title(5), created=at(5, 9), merged=at(5, 10),
              body=description("Follow-ups: None")),
        gh_pr(46, F01.title(6), created=at(6, 9), merged=at(6, 12),
              found=[gh_comment(46, 4601, DROP_46, at(6, 10))]),
        gh_pr(48, "[F01 test-fix] Check that --help writes nothing to stderr", "CLOSED",
              created=at(6, 13), body=description("Follow-ups: #43.1")),
        gh_pr(49, "[docs] Name the hooks' log file", "MERGED", created=at(6, 14), merged="",
              body=description("Follow-ups: #9.2")),
        gh_pr(50, "[F01 test-fix] Check the exit code of --version", created=at(7, 9),
              merged=at(7, 10), body=description("Follow-ups: #44.1, #43.2")),
        gh_pr(51, F02.title(1), created=at(7, 11), merged=at(7, 12)),
        gh_pr(52, F02.title(2), created=at(7, 13), merged=at(7, 14)),
        gh_pr(53, F02.title(3), "OPEN", created=at(8, 9), body=description(LINE_53)),
        gh_pr(54, DOCS_TITLE, "OPEN", created=at(8, 10), body=description(LINE_54)),
    ]


def main_issues() -> list:
    """F01's closed progress issue with the note that takes #43.6 and a block; F02's and F03's."""
    return [gh_issue(12, "F01", [gh_comment(12, 1201, TAKE_436, at(3, 14, 30), "issues"),
                                 gh_comment(12, 1202, ISSUE_BLOCK, at(3, 15), "issues")],
                     "CLOSED"),
            gh_issue(13, "F02"), gh_issue(14, "F03")]


def main_fakes(**more) -> dict:
    """Fakes keyword arguments for the main history, overridden by ``more``."""
    return {"prs": [stage_pr(53, F02, 3), pr(54, DOCS_TITLE, "troy-mode/f02-docs")],
            "all_prs": main_prs(), "all_issues": main_issues(), "labels": list(ALL_LABELS),
            **more}


def open_entry(fid: str, number: int, cid: int, heading: str, text: str, created: str,
               named_by: Sequence[int] = ()) -> dict:
    """One entry of ``follow_ups.open`` (design 6.7)."""
    return {"id": fid, "pr": number, "url": comment_url(number, cid), "heading": heading,
            "text": text, "created": created, "named_by": list(named_by)}


EXPECTED_OPEN = [
    open_entry("#9.1", 9, 901, H_SEC, T91, at(1, 9)),
    open_entry("#43.1", 43, 4301, H_R1, T431, at(3, 10), [53, 54]),
    open_entry("#43.3", 43, 4304, H_R2, T433, at(3, 12)),
    open_entry("#43.7", 43, 4306, H_RECORDED, T437, at(3, 14)),
]
EXPECTED_UNMATCHED = [
    {"pr": 53, "id": "#99.1", "why": "unknown"}, {"pr": 53, "id": "#43.9", "why": "unknown"},
    {"pr": 53, "id": "#44.1", "why": "closed"}, {"pr": 53, "id": "#43.5", "why": "dropped"},
    {"pr": 53, "id": "#43.6", "why": "taken"}, {"pr": 54, "id": "#44.2", "why": "dropped"},
]


def id_key(fid: str) -> tuple:
    """Sorts IDs by PR, then place: ``#9.1`` before ``#43.1`` before ``#43.10``."""
    found = ID.match(str(fid))
    return (int(found.group(1)), int(found.group(2))) if found else (10 ** 9, str(fid))


def unmatched_key(entry: Mapping) -> tuple:
    """Sorts ``unmatched`` entries by PR, then ID."""
    return (entry.get("pr") or 0, id_key(entry.get("id")))


def follow_ups_line(text: str) -> tuple:
    """The progress file's ``- Follow-ups:`` value and whether it comes right after "Waiting on
    Troy", or ``(None, False)`` when the file has no such line."""
    lines = text.split("\n")
    found = [i for i, line in enumerate(lines) if line.startswith("- Follow-ups:")]
    if len(found) != 1:
        return None, False
    index = found[0]
    after = index > 0 and lines[index - 1].startswith("- Waiting on Troy:")
    return lines[index][len("- Follow-ups:"):].strip(), after


# ------------------------------------------------------------------ running

def status_case(steps: Sequence, kwargs: Mapping, *extra: str) -> tuple:
    """Clones the origin and runs ``status --write-progress --json`` with the fakes.

    Returns:
        ``(outcome, fakes, project, progress file text or "")``.
    """
    fakes = Fakes(**dict(kwargs))
    project = Project(steps)
    out = project.status("--write-progress", *extra, fakes=fakes)
    text = project.read(PROGRESS) if project.exists(PROGRESS) else ""
    return out, fakes, project, text


def status_cases(cases: Mapping[str, tuple]) -> dict:
    """Runs ``status_case`` for each ``(steps, fakes kwargs)`` side by side."""
    names = list(cases)
    return dict(zip(names, parallel(lambda case: status_case(*case), [cases[n] for n in names])))


class FollowUpsCase(FlowCase):
    """Assertions shared by the ``status`` tests."""

    outs: dict = {}

    def report(self, name: str) -> dict:
        """A case's status report, exit 0."""
        return self.report_of(self.outs[name][0], 0, "status")

    def follow_ups(self, name: str) -> dict:
        """A case's ``follow_ups``, which must be an object."""
        found = self.report(name).get("follow_ups", "missing")
        self.assertIsInstance(found, dict, f"follow_ups is {found!r}")
        return found

    def open_ids(self, name: str) -> list:
        """The IDs of a case's open follow-ups, in the report's order."""
        return [entry.get("id") for entry in self.follow_ups(name).get("open") or []]


# ---------------------------------------------------------------- status

HUNDRED = [gh_comment(49, 5000 + i, "Thanks.", f"2026-11-03T{10 + i // 60:02d}:{i % 60:02d}:00Z")
           for i in range(100)]
LATE_REVIEW = gh_comment(49, 5100, review("Code Reviewer", 1, "approved", "Outside this PR:",
                                          f"- {T92}"), at(3, 12))


def hundred_fakes() -> dict:
    """The merged ``[docs]`` PR #49 lists exactly 100 comments; ``pr view 49`` gives a 101st,
    a review with a block."""
    found = [gh_pr(41 + i, F01.title(1 + i), created=at(2 + i, 8), merged=at(2 + i, 20))
             for i in range(6)]
    found.append(gh_pr(49, "[docs] Name the hooks' log file", created=at(3, 9), merged=at(3, 20),
                       found=HUNDRED))
    return {"prs": [], "all_prs": found, "all_issues": main_issues(), "labels": list(ALL_LABELS),
            "comments": {49: HUNDRED + [LATE_REVIEW]}}


def zero_fakes() -> dict:
    """One follow-up, #43.1, closed by the merged #50: none open."""
    found = [gh_pr(41 + i, F01.title(1 + i), created=at(2 + i, 8), merged=at(2 + i, 20))
             for i in range(6)]
    found[2]["comments"] = [gh_comment(43, 4301, R2_43, at(4, 10))]
    found.append(gh_pr(50, "[F01 test-fix] Count the last line", created=at(8, 9),
                       merged=at(8, 10), body=description("Follow-ups: #43.1")))
    return {"prs": [], "all_prs": found, "all_issues": main_issues(), "labels": list(ALL_LABELS)}


STATUS_CASES = {
    "main": (MAIN_STEPS, main_fakes()),
    "issues unreadable": (MAIN_STEPS, main_fakes(
        fail_on=[(["issue", "list", "--state", "all"], BAD_GATEWAY)])),
    "PRs unreadable": (MAIN_STEPS, main_fakes(
        fail_on=[(["pr", "list", "--state", "all"], BAD_GATEWAY)])),
    "issues turned off": (MAIN_STEPS, main_fakes(
        issues_enabled=False, fail_on=[(["issue", "list", "--state", "all"], DISABLED)])),
    "hundred comments": (MAIN_STEPS, hundred_fakes()),
    "none open": (MAIN_STEPS, zero_fakes()),
}
_SHARED: dict = {}


def status_outs() -> dict:
    """The status runs of ``STATUS_CASES``, run once for the classes that read them."""
    if "status" not in _SHARED:
        _SHARED["status"] = status_cases(STATUS_CASES)
    return _SHARED["status"]


class StatusFollowUpsTests(FollowUpsCase):
    """``status``'s ``follow_ups``: the block, the IDs, and how one ends (design 6.7)."""

    @classmethod
    def setUpClass(cls):
        """Runs status once per case, side by side (shared with ``ProgressLineTests``)."""
        cls.outs = status_outs()

    def test_open_follow_ups(self):
        """Planted bugs "findings after the block read as follow-ups", "IDs counted per round
        instead of per PR", "a closed (unmerged) PR's line closing", and "an open PR's line
        closing before merge": exactly #9.1, #43.1, #43.3, and #43.7 are open, oldest first by
        PR then place, each with its comment's URL, heading, time, text, and ``named_by``."""
        self.assertEqual(self.follow_ups("main").get("open"), EXPECTED_OPEN)

    def test_ids_by_pr_not_by_round_or_comment(self):
        """Round 2's line is #43.3, the ruling's #43.4, and the recorded comment's three are
        #43.5 to #43.7: the dropped #43.4 and #43.5 and the taken #43.6 are named with those
        IDs in ``unmatched``, and the recorded comment's last line is #43.7 in ``open``."""
        unmatched = {e.get("id"): e.get("why") for e in self.follow_ups("main").get("unmatched")
                     or []}
        self.assertEqual((unmatched.get("#43.5"), unmatched.get("#43.6")), ("dropped", "taken"))
        texts = {e.get("id"): e.get("text") for e in self.follow_ups("main").get("open") or []}
        self.assertEqual((texts.get("#43.3"), texts.get("#43.7")), (T433, T437))

    def test_no_follow_up_from_other_lines(self):
        """Planted bug "findings after the block read as follow-ups": no text holds a finding
        after the block, a bullet after finding 3, an attempt's, an escalation's, or Troy's
        block, a block on an issue, ``None``, or a recorded comment's other lines."""
        for entry in self.follow_ups("main").get("open") or []:
            with self.subTest(id=entry.get("id")):
                text = str(entry.get("text"))
                self.assertNotIn(NOT_ONE, text)
                self.assertFalse(text.startswith(("1.", "2.", "3.", "None", "A line",
                                                  "From the reviews")), text)
                self.assertNotEqual(text.strip(), "None")

    def test_dropped_and_taken_are_not_open(self):
        """Planted bug "dropped follow-ups listed as open": #43.5 (dropped alone), #43.4 and
        #44.2 (dropped together), and #43.6 (taken over by a note for F02) are not open, and
        neither are #9.2, #43.2, and #44.1, which merged PRs closed."""
        ids = self.open_ids("main")
        for fid in ("#43.4", "#43.5", "#44.2", "#43.6", "#9.2", "#43.2", "#44.1"):
            with self.subTest(id=fid):
                self.assertNotIn(fid, ids)

    def test_named_by(self):
        """#43.1 is named by the open #53 and #54, not by the closed #48; the others by none."""
        named = {e.get("id"): e.get("named_by") for e in self.follow_ups("main").get("open") or []}
        self.assertEqual(named, {"#9.1": [], "#43.1": [53, 54], "#43.3": [], "#43.7": []})

    def test_unmatched(self):
        """Each ID an open PR's line names that is no open follow-up: unknown (#99.1 of a PR
        that does not exist, #43.9 past PR 43's last), closed, dropped, or taken."""
        found = self.follow_ups("main").get("unmatched") or []
        self.assertEqual(sorted(found, key=unmatched_key),
                         sorted(EXPECTED_UNMATCHED, key=unmatched_key))

    def test_a_note_line_for_each_unmatched_id(self):
        """Each unmatched ID adds a line to the report's notes that names the ID and the PR."""
        notes = [str(n) for n in self.report("main")["notes"]]
        for entry in EXPECTED_UNMATCHED:
            with self.subTest(id=entry["id"], pr=entry["pr"]):
                number = re.compile(rf"(?<![\d.]){entry['pr']}(?![\d.])")
                found = [n for n in notes if entry["id"] in n and number.search(n)]
                self.assertTrue(found, notes)

    def test_no_error(self):
        """``follow_ups.error`` is null when the PRs and the issues were read."""
        self.assertIsNone(self.follow_ups("main").get("error", "missing"))

    def test_one_pr_list_call(self):
        """The follow-ups cost no gh call of their own: one ``gh pr list --state all`` with the
        design's fields, and no ``pr view`` of #9, #48, or #49, whose follow-up data only the
        list gives (other parts of status read merged stage PRs' comments already). Old code
        passes this: it is behavior that must stay."""
        calls = self.outs["main"][1].gh_argvs()
        self.assertEqual([a for a in calls if a[:4] == ["pr", "list", "--state", "all"]],
                         [ALL_PRS_ARGS])
        viewed = {a[2] for a in calls if a[:2] == ["pr", "view"]}
        self.assertEqual(viewed & {"9", "48", "49"}, set(), viewed)

    def test_issues_unreadable(self):
        """A failing ``gh issue list``: no follow-up is known; ``error`` says why, the lists are
        empty, and a note says so; status goes on (exit 0)."""
        self.assert_not_read("issues unreadable")

    def test_prs_unreadable(self):
        """A failing ``gh pr list --state all``: the same."""
        self.assert_not_read("PRs unreadable")

    def assert_not_read(self, name: str) -> None:
        """``error`` names the gh error, ``open`` and ``unmatched`` are empty, and a note says
        the follow-ups could not be read."""
        found = self.follow_ups(name)
        self.assertIsInstance(found.get("error"), str, found)
        self.assertIn("502", found["error"])
        self.assertEqual((found.get("open"), found.get("unmatched")), ([], []))
        notes = [str(n) for n in self.report(name)["notes"]]
        self.assertTrue([n for n in notes if re.search(r"(?i)follow-ups?\b", n)], notes)

    def test_issues_turned_off_still_reads_the_prs(self):
        """Issues turned off: status reads the PR list itself and no note can take one over, so
        #43.6 is open too, named by #53; ``error`` is null."""
        found = self.follow_ups("issues turned off")
        self.assertIsNone(found.get("error", "missing"))
        self.assertEqual(self.open_ids("issues turned off"),
                         ["#9.1", "#43.1", "#43.3", "#43.6", "#43.7"])
        named = {e.get("id"): e.get("named_by") for e in found.get("open") or []}
        self.assertEqual(named.get("#43.6"), [53])
        calls = self.outs["issues turned off"][1].gh_argvs()
        self.assertEqual([a for a in calls if a[:4] == ["pr", "list", "--state", "all"]],
                         [ALL_PRS_ARGS])

    def test_pr_with_a_hundred_comments_is_read_again(self):
        """#49 lists 100 comments: status reads it again with ``gh pr view 49 --json
        comments,reviews``, whose 101st comment holds #49.1."""
        calls = self.outs["hundred comments"][1].gh_argvs()
        self.assertIn(["pr", "view", "49", "--json", "comments,reviews"], calls)
        self.assertEqual(self.open_ids("hundred comments"), ["#49.1"])

    def test_none_open(self):
        """#43.1 closed by #50: ``open`` and ``unmatched`` are empty and ``error`` null."""
        self.assertEqual(self.follow_ups("none open"),
                         {"open": [], "unmatched": [], "error": None})


class ProgressLineTests(FollowUpsCase):
    """The progress file's ``- Follow-ups:`` line (design 6.7 and 5.2)."""

    @classmethod
    def setUpClass(cls):
        """Reuses the status runs, which wrote the progress file."""
        cls.outs = status_outs()

    def line(self, name: str) -> tuple:
        """A case's line value and whether it comes right after "Waiting on Troy"."""
        self.assertIs(self.report(name)["progress"]["written"], True)
        return follow_ups_line(self.outs[name][3])

    def test_count_and_ids(self):
        """Four open, their IDs in brackets oldest first by PR (#9 before #43), right after
        "Waiting on Troy"."""
        self.assertEqual(self.line("main"), ("4 open (#9.1, #43.1, #43.3, #43.7)", True))

    def test_none_open(self):
        """``- Follow-ups: 0 open``, with no brackets."""
        self.assertEqual(self.line("none open"), ("0 open", True))

    def test_not_read(self):
        """``- Follow-ups: not read`` when the issues or the PRs cannot be read."""
        for name in ("issues unreadable", "PRs unreadable"):
            with self.subTest(case=name):
                self.assertEqual(self.line(name), ("not read", True))

    def test_not_read_without_origin(self):
        """A repository without origin/main: ``follow_ups`` is null, gh is not called, and the
        progress file says ``not read``."""
        folder = new_dir("local")
        git(folder, "init", "-q", "-b", "main")
        write_file(folder, "README.md", "# local\n")
        write_file(folder, ".troy-mode/config.toml", "")
        git(folder, "add", "README.md")
        git(folder, "commit", "-q", "-m", "Initial commit")
        fakes = Fakes(fail=True)
        out = run_engine(["status", "--write-progress", "--repo", folder, "--json"], SCRATCH,
                         fakes)
        report = self.report_of(out, 0, "status")
        self.assertIsNone(report.get("follow_ups", "missing"))
        self.assertEqual(fakes.gh_calls(), [])
        text = (folder / PROGRESS).read_bytes().decode("utf-8")
        self.assertEqual(follow_ups_line(text), ("not read", True), text)

    def test_a_change_rewrites_the_file(self):
        """The line is one that says where the project stands: once #43.1 is dropped, a plain
        ``status`` rebuilds the file with ``0 open``; run again, it leaves the file alone."""
        steps = [base_step(project_files((F01, F02, F03))), *stages(F01, 6)]
        found = [gh_pr(41 + i, F01.title(1 + i), created=at(2 + i, 8), merged=at(2 + i, 20))
                 for i in range(6)]
        found[2]["comments"] = [gh_comment(43, 4301, R2_43, at(4, 10))]
        before = {"all_prs": found, "all_issues": main_issues(), "labels": list(ALL_LABELS)}
        dropped = [dict(p) for p in found]
        dropped[2] = dict(found[2], comments=found[2]["comments"] + [gh_comment(
            43, 4302, "Follow-up dropped: #43.1\n\nF02's design counts it.", at(4, 11))])
        after = dict(before, all_prs=dropped)
        project = Project(steps)
        first = self.report_of(project.status("--write-progress", fakes=Fakes(**before)))
        self.assertIs(first["progress"]["written"], True)
        self.assertEqual(follow_ups_line(project.read(PROGRESS)), ("1 open (#43.1)", True))
        second = self.report_of(project.status(fakes=Fakes(**after)))
        self.assertEqual((second["progress"]["written"], second["progress"]["rebuilt"]),
                         (True, True))
        self.assertEqual(follow_ups_line(project.read(PROGRESS)), ("0 open", True))
        third = self.report_of(project.status(fakes=Fakes(**after)))
        self.assertIs(third["progress"]["written"], False)


# ---------------------------------------------------------------- waits

T_DEPENDENCY = "a new dependency: requests"
ESC_53 = escalation(T_DEPENDENCY, "W8")
R1_53 = review("Code Reviewer", 1, "changes-requested", "1. Naming: rename count() to "
               "count_lines().", "", "Outside this PR:",
               "- Count tabs too; src/wordcount/f02.py:5; Developer")
DROP_53 = "Follow-up dropped: #53.1\n\nF03's design counts tabs."
RECORDED_53 = (f"{H_RECORDED}\n\n- Count blank lines; src/wordcount/f02.py:8; Developer")
TROY_53 = "Go on as recommended."
WAIT_CASES = {
    "drop after the escalation": (R1_53, ESC_53, DROP_53),
    "recorded after the escalation": (R1_53, ESC_53, RECORDED_53),
    "Troy, then a drop": (R1_53, ESC_53, TROY_53, DROP_53),
    "drop and recorded after a review": (R1_53, DROP_53, RECORDED_53),
}


def wait_fakes(bodies: Sequence[str]) -> dict:
    """The open PR #53, F02's mock, with these comments, in ``pr view`` and in the list."""
    found = [gh_comment(53, 5301 + i, body, at(9, 10 + i)) for i, body in enumerate(bodies)]
    prs = ([gh_pr(41 + i, F01.title(1 + i), created=at(2 + i, 8), merged=at(2 + i, 20))
            for i in range(6)]
           + [gh_pr(51, F02.title(1), created=at(8, 8), merged=at(8, 9)),
              gh_pr(52, F02.title(2), created=at(8, 10), merged=at(8, 11)),
              gh_pr(53, F02.title(3), "OPEN", created=at(9, 9), body=description(), found=found)])
    return {"prs": [stage_pr(53, F02, 3)], "comments": {53: found}, "all_prs": prs,
            "all_issues": main_issues(), "labels": list(ALL_LABELS)}


class WaitTests(FollowUpsCase):
    """``Follow-up dropped:`` and ``Follow-ups recorded:`` say nothing about their PR: no wait
    ends, no round counts, and ``troy_comments`` stays (design 6.7 and 8.4)."""

    @classmethod
    def setUpClass(cls):
        """Runs status once per case, side by side."""
        cls.outs = status_cases({name: (MAIN_STEPS, wait_fakes(bodies))
                                 for name, bodies in WAIT_CASES.items()})

    def entry(self, name: str) -> dict:
        """PR #53's entry of ``open_prs``."""
        found = [p for p in self.report(name)["open_prs"] if p["number"] == 53]
        self.assertEqual(len(found), 1, self.report(name)["open_prs"])
        return found[0]

    def test_drop_or_record_does_not_end_the_wait(self):
        """Planted bug "a drop comment ending a wait": after the W8 escalation, a drop or a
        recorded comment leaves #53 escalated and waiting on W8, with no comment of Troy's."""
        for name in ("drop after the escalation", "recorded after the escalation"):
            with self.subTest(case=name):
                entry = self.entry(name)
                self.assertEqual((entry["waiting_for_troy"], entry["escalated"],
                                  entry.get("wait")), (True, True, "W8"))
                self.assertEqual(entry["troy_comments"], [])
                self.assertEqual(self.report(name)["waiting_on_troy"],
                                 f"W8, PR #53: Escalation: {T_DEPENDENCY}")

    def test_troys_comment_stays(self):
        """Troy's reply ends the wait; the drop after it leaves ``troy_comments`` as it was."""
        entry = self.entry("Troy, then a drop")
        self.assertEqual((entry["waiting_for_troy"], entry["escalated"]), (False, False))
        self.assertEqual(entry["troy_comments"], [TROY_53])

    def test_no_round_and_not_troys(self):
        """A drop and a recorded comment after round 1: still round 1, no attempt, no comment
        of Troy's, and nothing waits."""
        entry = self.entry("drop and recorded after a review")
        self.assertEqual((entry["rounds"], entry["attempts"], entry["troy_comments"]), (1, 0, []))
        self.assertIs(entry["waiting_for_troy"], False)
        nxt = self.report("drop and recorded after a review")["next"]
        self.assertEqual((nxt.get("action"), nxt.get("pr"), nxt.get("rounds")),
                         ("continue-pr", 53, 1))

    def test_follow_ups_of_an_open_pr(self):
        """An open PR's follow-ups come from its comments too: #53.1 dropped, and the recorded
        comment's line is #53.2."""
        self.assertEqual(self.open_ids("drop after the escalation"), [])
        self.assertEqual(self.open_ids("recorded after the escalation"), ["#53.1", "#53.2"])
        self.assertEqual(self.open_ids("drop and recorded after a review"), ["#53.2"])


# ---------------------------------------------------------------- note

NOTE_TEXT = "F03 keeps the probes' names in its doc comment.\n"
NOTE_CASES = {
    "take #43.1": "#43.1, Code Reviewer, round 1",
    "PR source": "#43, Code Reviewer, round 1",
    "from chat": "Troy, in chat",
    "unknown place": "#43.9, Code Reviewer, round 1",
    "unknown PR": "#77.1, Code Reviewer, round 1",
    "closed": "#43.2, Code Reviewer, round 1",
    "dropped": "#43.5, Code Reviewer, round 1",
    "taken": "#43.6, Code Reviewer, round 1",
}
REFUSED = {"unknown place": "#43.9", "unknown PR": "#77.1", "closed": "#43.2",
           "dropped": "#43.5", "taken": "#43.6"}


def github_clone(steps: Sequence) -> Project:
    """A clone whose ``remote.origin.url`` names GitHub, mapped back to the bare origin."""
    project = Project(steps)
    project.git("config", "remote.origin.url", ORIGIN_URL)
    project.git("config", f"url.{project.origin.as_posix()}.insteadOf", ORIGIN_URL)
    return project


def notes_files(project: Project) -> list:
    """Every file under ``<git dir>/troy-mode/flow/notes``."""
    folder = project.git_dir() / "troy-mode" / "flow" / "notes"
    return sorted(p.name for p in folder.rglob("*") if p.is_file()) if folder.is_dir() else []


def note_case(source: str) -> tuple:
    """Runs ``note --for F03 --from <source> --file <text> --json`` on the main history.

    Returns:
        ``(outcome, fakes, project)``.
    """
    project, fakes = github_clone(MAIN_STEPS), Fakes(**main_fakes())
    folder = new_dir("notetext")
    write_file(folder, "note.md", NOTE_TEXT)
    out = project.run("note", "--for", "F03", "--from", source, "--file", folder / "note.md",
                      fakes=fakes)
    return out, fakes, project


class NoteTests(FlowCase):
    """``note --from "#<PR>.<n>, ..."`` takes a follow-up over (design 6.7, ``note``)."""

    @classmethod
    def setUpClass(cls):
        """Runs each case on its own clone, side by side."""
        cls.outs = dict(zip(NOTE_CASES, parallel(note_case, list(NOTE_CASES.values()))))

    def written(self, name: str, issue: int) -> dict:
        """Exit 0, the note on the issue, and the file's body with the source as given."""
        out, _, _ = self.outs[name]
        report = self.report_of(out, 0, "note")
        self.assertEqual((report.get("issue"), report.get("source")),
                         (issue, NOTE_CASES[name]), out.describe())
        self.assertEqual(Path(report["file"]).read_bytes(),
                         f"Note for F03, from {NOTE_CASES[name]}\n\n{NOTE_TEXT}".encode("utf-8"))
        return report

    def test_takes_an_open_follow_up(self):
        """``#43.1`` goes on the progress issue of PR 43's feature, F01's #12, as a ``#43``
        source does, and ``follow_up`` is ``#43.1``."""
        report = self.written("take #43.1", 12)
        self.assertEqual(report.get("follow_up", "missing"), "#43.1")

    def test_other_sources_take_none(self):
        """``#43`` (F01's #12) and ``Troy, in chat`` (F03's #14): ``follow_up`` is null."""
        for name, issue in (("PR source", 12), ("from chat", 14)):
            with self.subTest(case=name):
                self.assertIsNone(self.written(name, issue).get("follow_up", "missing"))

    def test_refuses_an_id_that_is_no_open_follow_up(self):
        """An unknown, closed, dropped, or taken ID: exit 1, a problem that names it, and no
        file written."""
        for name, fid in REFUSED.items():
            with self.subTest(case=name):
                out, _, project = self.outs[name]
                report = self.report_of(out, 1, "note")
                problems = [str(p if isinstance(p, str) else p.get("message", p))
                            for p in report["problems"]]
                self.assertTrue([p for p in problems if fid in p], out.describe())
                self.assertEqual(notes_files(project), [])

    def test_reads_the_follow_ups_from_its_one_pr_list(self):
        """The take reads the PRs with the one ``gh pr list --state all`` call and no
        ``pr view``."""
        calls = self.outs["take #43.1"][1].gh_argvs()
        self.assertEqual([a for a in calls if a[:4] == ["pr", "list", "--state", "all"]],
                         [ALL_PRS_ARGS])
        self.assertEqual([a for a in calls if a[:2] == ["pr", "view"]], [])


if __name__ == "__main__":
    unittest.main()
