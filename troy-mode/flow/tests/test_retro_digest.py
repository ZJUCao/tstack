"""``retro --digest``: the digest's window, folders, lines, report, and files (S9 contract 1 to 5).

Written from the step S9 contract and F17 design 8 before the code. One clone (A) with a
``git worktree add`` worktree, and one config folder whose ``projects`` holds A's three
folders: the main checkout's (sessions S0 and S1), the worktree's (S2), and a desktop app
folder ``<A's slug>--claude-worktrees-agent-x`` (S3), next to two folders of other projects and
clone B's own folder. Four runs, side by side:

- M1: ``retro --tag v0.2.0 --digest --json`` from A's worktree, over an older
  ``v0.2.0.md`` and ``v0.2.0.json``;
- M4: ``retro --tag v0.1.0 --digest --json`` on A's main checkout, the first version;
- M2: ``retro --tag v0.2.0 --digest`` with text output on clone B, with ``--transcripts``
  naming A's three folders;
- M3: ``retro --tag v0.2.0 --json`` on clone C, without ``--digest``.

The v0.2.0 window is after v0.1.0's release commit ``r1`` (not the patch v0.1.1's, two
minutes later) up to v0.2.0's ``r3``. Its lines, by section: 5 role runs, 7 refused tool calls,
5 hung commands, 3 waits, 3 stops, 8 of Troy's messages, and 4 review findings.

Planted bugs of the S9 contract (section 9) caught here:

- 1 "a role run of a later session is left out":
  ``test_role_run_of_a_later_session_is_in`` and ``test_role_run_lines``.
- 2 "another project's transcript is read": ``test_other_projects_are_not_read``.
- 5 "the digest is posted": ``test_gh_calls_only_read`` and ``test_gh_calls_are_retros``.
- 6 "the previous version's runs are in (inclusive start, or a patch starts the window)":
  ``test_window_starts_after_the_previous_versions_release``.
- 7 "the runs after the tag are in": ``test_window_ends_at_the_tags_release``.
- 9 "Troy's message cut at 199 or 201, or not cut": ``test_troy_message_cut_to_200``.
- 10 "a sidechain user record or a tool result read as Troy's": ``test_troy_lines``.
- 11 "refused tool calls" (no ``is_error``, permission refusals left out, the hook prefix
  kept): ``test_refused_lines``.
- 12 "hung commands" (the banner missed, no command, an ordinary error read as a hang):
  ``test_hung_lines``.
- 13 "stops" (a usage-limit stop or a compaction missed, ``preTokens`` left out):
  ``test_stop_lines``.
- 14 "review findings" (lines after the block, an approving review's lines):
  ``test_finding_lines``.
- 15 "a wait's hours left out, or the comment's time wrong": ``test_wait_lines``.
- 16 "the file": under the working tree (``test_file_is_under_the_common_git_folder``), an
  older file kept (``test_file_is_utf8_lf_and_replaces_the_older_one`` and
  ``test_report_file_is_the_printed_report``), a file without ``--digest``
  (``test_without_digest_no_key_and_no_file``), the report's file missing, different from the
  printed report, or holding the digest's text (``test_report_file_is_the_printed_report``).
  On exit 1: ``test_retro_digest_exits``.
- 18 "the report or the text output holds the digest's text":
  ``test_report_holds_no_digest_text`` and ``test_text_output_names_the_path``.
- 19 "a role run's result: the first ``Result:``, or no ``SubagentHandback`` report":
  ``test_role_run_lines`` (TM1 F02 and DV2 F02).
- 20 "a role run's cost without its helpers, or its minutes not rounded":
  ``test_role_run_lines`` (DV2 F02's $1.75; 170 s, 1,250 s, 115 s, and 40 s).
- 21 "a passing check listed under failed checks": ``test_role_run_lines`` (DV2 F02, CR1 F02).

Planted bugs 8 and 17 are caught in ``test_retro_digest_limit`` and ``test_retro_digest_exits``.

Choices where the contract leaves the detail open (each test holds only to the contract):

- Lines are compared with runs of spaces made one and no trailing space (``norm``), since the
  contract does not say whether a reason keeps the space after ``hook error:``.
- The Read line's ``<a>`` (other agents) is not pinned; ``<s>`` is the session files read and
  ``<r>`` the role runs in the window, as the report's ``sessions`` and ``role_runs``.
- A JSON input of one key is accepted with ``json.dumps``'s default separators or compact ones.
- A wait's hours are values whose 2-place and shortest forms agree (0.75, 0.33).
- A run's report is one text: each run here writes its ``Checks:`` lines without bullets,
  and no report but the last one has a failing check.
- A slash command with empty arguments gives just its name.
- "Its gh calls are retro's reads" is checked as a set: reading a PR's comments again for the
  digest is allowed.
- Waits and findings come from PR comments whose times lie inside the window, so these tests
  do not depend on whether those lines are windowed by time.

On ``origin/main`` (``fbdacea``), where ``retro`` has no ``--digest``, every test fails except
``test_without_digest_no_key_and_no_file``, which checks what must stay as it is.

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p test_retro_digest.py -v
"""

import json
import re
import unittest
from pathlib import Path

from digest_helpers import (
    AR, CR, DIGEST_KEYS, DV, IF, KINDS, NOT_FOUND, SECTIONS, SENTENCE, STEPS, TE, TM, UNPRICED,
    Folder, api_error, at, brief, clock, common_dir, compaction, gh_fakes, gh_findings, gh_waits,
    handback, header_lines, headings, is_read, listed, norm, read_digest, release_times,
    retro_dir, run_retro, say, section_lines, slash, slug_of, tool_call, tool_result, troy,
    user, worktree_paths,
)
from flow_helpers import FlowCase, Project, git, new_dir, parallel, same_path, write_file

S0, S1, S2, S3 = (f"5e55d00{n}-0000-4000-8000-00000000000{n}" for n in range(4))
PUSH_DENIED = ("Permission for this action was denied by the auto mode classifier. "
               "Reason: Pushing to main is not allowed.")
REJECT = ("The user doesn't want to proceed with this tool use.\n\nThe tool use was rejected "
          "(eg. if it was a file edit, the new_string was NOT written out to the file).\t  STOP "
          "what you are doing and wait for the user to tell you how to proceed.")
LONG_TROY = " \t\n ".join(f"w{i:05d}" for i in range(40))  # 279 characters once collapsed
LONG_COMMAND = "echo " + "a" * 245
BANNER = ('Python 3.12.7 (main, Oct 1 2024, 08:00:00) [MSC v.1941 64 bit (AMD64)] on win32\n'
          'Type "help", "copyright", "credits" or "license" for more information.\n>>> ')
URL_JSON = '{"url": "https://example.com/spec"}'
DV_MYPY = ("mypy --strict src: FAILED, "
           + "src/wordcount/f02.py:12: error: incompatible types; " * 3).rstrip()
DV_REPORT = ("Summary: F02's count_lines is in, but two tests still fail.\n"
             "Changed files: src/wordcount/f02.py\n"
             "Checks: pytest -q tests: 2 failed, 10 passed\n"
             "ruff check src: passed\n"
             f"{DV_MYPY}\n"
             "pyright src: passes\n"
             "Tests: tests/test_f02.py has a failing case\n"
             "Result: failed")
DV_CHECKS = f"pytest -q tests: 2 failed, 10 passed; {DV_MYPY[:120]}"
CR_REPORT = ("Summary: Two findings, and the tests fail when run twice.\n"
             "Findings:\n1. R05: count_lines has no doc comment.\n2. R07: the loop is too deep.\n"
             "Checks: ruff check src: passed\npytest -q: 12 passed\n"
             "Tests: the failing case is covered\n"
             "Result: changes-requested")
# Texts of the transcripts that only the digest may hold (contract 1 and 5).
TEXT_MARKERS = ("# Sessions of", "## Role runs", "## Troy's messages", "This file stays on this PC",
                "Start v0.2 with F02.", "Go on with F02's tests.", "Pushing to main is not allowed",
                "Command timed out after 2m", "5-hour limit reached", "Review F02 now.")
OTHER_MARKERS = ("Other project one.", "Other project two.", "Clone B's own folder.", "AR2")


def collapse(text: str) -> str:
    """Whitespace runs made single spaces."""
    return re.sub(r"\s+", " ", text)


def write_sessions(main: Folder, worktree: Folder, desktop: Folder, r1: int, r3: int) -> None:
    """Writes sessions S0 to S3 and their subagents (the module docstring)."""
    def t(minutes: int, seconds: int = 10) -> int:
        return at(r1, minutes, seconds)
    main.session(
        S0, troy(r1 - 600, "Plan v0.1's release."), say(r1 - 590, "Planning.", 1),
        troy(r1, "At the release commit."), troy(r1 + 20, "Start v0.2 with F02."),
        say(r1 + 30, "Starting F02.", 1))
    main.agent(S0, "ate00001", TE, user(r1, brief("TE5", "v0.1", "End-to-end tests")),
               tool_call(r1 + 20, "toolu_old1", "Bash",
                         {"command": "git push origin troy-mode/v0.1-tests"}),
               tool_result(r1 + 22, "toolu_old1",
                           "PreToolUse:Bash hook error: [guard.py]: the branch is not yours"),
               say(r1 + 25, "Summary: The version tests are in.\nChecks: None\nResult: done", 20))
    main.agent(S0, "agp00001", "general-purpose", user(r1 - 200, "Find the old notes."),
               tool_call(r1 - 195, "toolu_old2", "Write", {"file_path": "notes/x.md",
                                                           "content": "x"}),
               tool_result(r1 - 190, "toolu_old2",
                           "PreToolUse:Write hook error: [guard.py]: an old refusal"),
               say(r1 - 185, "Done.", 1))
    main.agent(S0, "aif00001", IF, user(t(1), brief("IF1", "F02")),
               say(t(1) + 170, "Summary: F02's design is written.\nChecks: None\nResult: done",
                   50))
    main.session(
        S1, slash(t(5), "/troy-mode", "build v0.2"),
        troy(t(6), "Caveat: The messages below were generated by the user while running local "
                   "commands.", isMeta=True),
        troy(t(7), "<local-command-stdout>Set model to Opus</local-command-stdout>"),
        troy(t(8), "A sidechain prompt.", isSidechain=True),
        troy(t(9), LONG_TROY),
        tool_call(t(12, 5), "toolu_12", "Bash", {"command": "git push origin main"}),
        tool_result(t(12), "toolu_12", PUSH_DENIED),
        tool_call(t(13, 5), "toolu_13", "Write", {"file_path": "docs/x.md", "content": "x"}),
        tool_result(t(13), "toolu_13", "PreToolUse:Write hook error: [python3 hooks/guard.py]: "
                                       "scope: docs/x.md is not in your files"),
        tool_call(t(14, 5), "toolu_14", "Bash", {"command": "pytest -q"}),
        tool_result(t(14), "toolu_14", "Exit code 1\n2 failed, 3 passed"),
        tool_call(t(15, 5), "toolu_15", "Bash", {"command": "cat .git/troy-mode/hooks.log"}),
        tool_result(t(15), "toolu_15", "PreToolUse:Bash hook error: a line of an old log",
                    is_error=False),
        tool_call(t(16, 5), "toolu_16", "Bash", {"command": "rm -rf build"}),
        tool_result(t(16), "toolu_16",
                    "Permission to use Bash with command rm -rf build has been denied."),
        tool_result(t(17), "toolu_unknown", REJECT),
        api_error(t(30), "5-hour limit reached - resets 3pm (UTC)", "rate_limit"),
        api_error(t(31), "API Error: 500 Internal server error", "server_error"),
        compaction(t(32), "auto", 167432),
        troy(t(33), "This session is being continued from a previous conversation that ran out "
                    "of context.", isCompactSummary=True),
        troy(t(34), "全按推荐", blocks=True),
        tool_call(t(35, 5), "toolu_35", "Read", {"file_path": "README.md"}),
        tool_result(t(35), "toolu_35", "# wordcount", is_error=False),
        troy(t(40), "<system-reminder>Keep the rules in mind.</system-reminder>"))
    main.agent(S1, "atm00001", TM, user(t(10), brief("TM1", "F02")),
               say(t(12, 15), "Summary: The plan needs one answer.\nChecks: None\n"
                              "Question: Should F02 count blank lines?\nResult: needs-answer", 10),
               user(t(25), "Count them."),
               say(t(10) + 1250, "Summary: The test plan is written.\nChecks: None\nResult: done",
                   20))
    main.agent(S1, "aex00001", "Explore", user(t(20), "Run the F02 tests."),
               tool_call(t(21, 5), "toolu_21", "Bash",
                         {"command": "python -m pytest -q tests/test_f02.py\necho done"}),
               tool_result(t(21), "toolu_21", "Command timed out after 2m 0.0s\n....F"),
               tool_call(t(22, 5), "toolu_22", "Edit", {"file_path": "src/wordcount/f02.py",
                                                         "old_string": "a", "new_string": "b"}),
               tool_result(t(22), "toolu_22",
                           "PostToolUse:Edit hook error: [ruff format]: reformatted the file"),
               say(t(22, 15), "The tests hang.", 5))
    worktree.session(
        S2, troy(t(60), "Go on with F02's tests."), slash(t(61), "/clear", ""),
        tool_call(t(75, 5), "toolu_75", "WebFetch", {"url": "https://example.com/spec"}),
        tool_result(t(75), "toolu_75", "Request timed out after 60 seconds"),
        tool_call(t(76, 5), "toolu_76", "Bash", {"command": LONG_COMMAND}),
        tool_result(t(76), "toolu_76", "Command timed out after 10m 0.0s"),
        tool_call(t(77, 5), "toolu_77", "Bash", {"command": "make build"}),
        tool_result(t(77), "toolu_77",
                    "Error: the build failed\nThe step timed out after 5 minutes"),
        tool_call(t(78, 5), "toolu_78", "Bash", {"command": "python print_x.py"}),
        tool_result(t(78), "toolu_78", "x" * 1200 + "\n" + BANNER, is_error=False),
        troy(r3, "Tag v0.2.0 when ready."), troy(r3 + 30, "After the tag."),
        api_error(r3 + 95, "5-hour limit reached - resets 9pm (UTC)", "rate_limit"))
    worktree.agent(S2, "adv00001", DV, user(t(70), brief("DV2", "F02")),
                   compaction(t(70, 20), "manual", None), say(t(71, 5), "Working on F02.", 125),
                   handback(t(72, 5), DV_REPORT))
    worktree.agent(S2, "agp00002", "general-purpose", user(t(71, 10), "Check the interpreter."),
                   tool_call(t(71, 15), "toolu_h1", "Bash",
                             {"command": "D:/miniforge3/envs/wordcount/python.exe -"}),
                   tool_result(t(71, 20), "toolu_h1", BANNER, is_error=False),
                   say(t(71, 22), "It waits for input.", 40), parent="adv00001")
    worktree.agent(S2, "agp00003", "general-purpose", user(t(73), "Find count_lines."),
                   tool_call(t(73, 12), "toolu_h2", "Grep", {"pattern": "def count_lines",
                                                             "path": "src"}),
                   tool_result(t(73, 15), "toolu_h2", "Search did not complete within 30 seconds"),
                   say(t(73, 20), "Not found in time.", 10), parent="agp00002")
    worktree.agent(S2, "ate00002", TE, user(t(80, 5), "Write the tests for the new module.\n"
                                                      "Read first:\n- docs/requirements.md\n"),
                   say(t(80, 8), "Starting.", 7, UNPRICED), say(t(80, 10), "Writing.", 30),
                   tool_call(t(80, 12), "toolu_te", "Write", {"file_path": "src/x.py",
                                                              "content": "x"}),
                   tool_result(t(80, 15), "toolu_te",
                               "PermissionRequest:Write hook error: [guard]: not your file"),
                   say(t(80, 45), "Stopped here."))
    worktree.agent(S2, "acr00002", CR, user(r3 + 60, brief("CR2", "F02")),
                   tool_call(r3 + 70, "toolu_late", "Bash", {"command": "gh pr merge 99"}),
                   tool_result(r3 + 72, "toolu_late",
                               "PreToolUse:Bash hook error: [guard.py]: a late refusal"),
                   say(r3 + 90, "Summary: Reviewed.\nChecks: None\nResult: approved", 20))
    desktop.session(S3, troy(t(90), "Review F02 now."), say(t(90, 20), "Starting CR1.", 1))
    desktop.agent(S3, "acr00001", CR, user(t(95), brief("CR1", "F02")),
                  say(t(95) + 300, CR_REPORT, 20))


def write_others(projects: Path, slug: str, b_slug: str, r1: int) -> None:
    """Two folders of other projects and clone B's own folder, each with a message and an AR2
    role run in the window."""
    names = ((f"{slug}-other", "Other project one."),
             (f"{slug}2--claude-worktrees-y", "Other project two."),
             (b_slug, "Clone B's own folder."))
    for n, (name, marker) in enumerate(names):
        sid = f"0be5d00{n}-0000-4000-8000-00000000000{n}"
        folder = Folder(projects / name)
        folder.session(sid, troy(at(r1, 50), marker), say(at(r1, 50, 20), "Going on.", 1))
        folder.agent(sid, f"aar0000{n}", AR, user(at(r1, 51), brief("AR2", "F09")),
                     say(at(r1, 52), "Summary: Done.\nChecks: None\nResult: done", 5))


def expected_lines(r1: int, r3: int) -> dict:
    """The v0.2.0 digest's lines by section (contract 3)."""
    def t(minutes: int, seconds: int = 10) -> str:
        return clock(at(r1, minutes, seconds))
    return {
        "Role runs": [
            f"- {t(1)} | Interface Designer | IF1 | F02 | done | 3 min | $0.50 | "
            "failed checks: none",
            f"- {t(10)} | Test Manager | TM1 | F02 | done | 21 min | $0.30 | failed checks: none",
            f"- {t(70)} | Developer | DV2 | F02 | failed | 2 min | $1.75 | "
            f"failed checks: {DV_CHECKS}",
            f"- {t(80, 5)} | Test Engineer | ? | ? | no report | 1 min | at least $0.30 | "
            "failed checks: none",
            f"- {t(95)} | Code Reviewer | CR1 | F02 | changes-requested | 5 min | $0.20 | "
            "failed checks: none"],
        "Refused tool calls": [
            f"- {clock(r1 + 22)} | Test Engineer TE5 v0.1 | Bash | "
            "hook: [guard.py]: the branch is not yours",
            f"- {t(12)} | main session | Bash | permission: Pushing to main is not allowed.",
            f"- {t(13)} | main session | Write | hook: [python3 hooks/guard.py]: scope: docs/x.md "
            "is not in your files",
            f"- {t(16)} | main session | Bash | permission: Permission to use Bash with command "
            "rm -rf build has been denied.",
            f"- {t(17)} | main session | ? | permission: {collapse(REJECT)[:200]}",
            f"- {t(22)} | agent | Edit | hook: [ruff format]: reformatted the file",
            f"- {t(80, 15)} | Test Engineer ? ? | Write | hook: [guard]: not your file"],
        "Commands that hung or hit their time limit": [
            f"- {t(21)} | agent | Bash | python -m pytest -q tests/test_f02.py | "
            "Command timed out after 2m 0.0s",
            f"- {t(71, 20)} | agent | Bash | D:/miniforge3/envs/wordcount/python.exe - | "
            f"{BANNER.split(chr(10))[0]}",
            f"- {t(73, 15)} | agent | Grep | def count_lines | "
            "Search did not complete within 30 seconds",
            f"- {t(75)} | main session | WebFetch | {URL_JSON} | "
            "Request timed out after 60 seconds",
            f"- {t(76)} | main session | Bash | {LONG_COMMAND[:200]} | "
            "Command timed out after 10m 0.0s"],
        "Waits for Troy": gh_waits(r1),
        "Usage-limit stops and compactions": [
            f"- {t(30)} | main session | usage limit: 5-hour limit reached - resets 3pm (UTC)",
            f"- {t(32)} | main session | compaction: auto, 167,432 tokens before",
            f"- {t(70, 20)} | Developer DV2 F02 | compaction: manual, ? tokens before"],
        "Troy's messages": [
            f"- {clock(r1 + 20)} | Start v0.2 with F02.",
            f"- {t(5)} | /troy-mode build v0.2",
            f"- {t(9)} | {collapse(LONG_TROY)[:200]}",
            f"- {t(34)} | 全按推荐",
            f"- {t(60)} | Go on with F02's tests.",
            f"- {t(61)} | /clear",
            f"- {t(90)} | Review F02 now.",
            f"- {clock(r3)} | Tag v0.2.0 when ready."],
        "Review findings": gh_findings(r1),
    }


class DigestTests(FlowCase):
    """The digest of v0.2.0 and of v0.1.0, and retro without ``--digest`` (module docstring)."""

    @classmethod
    def setUpClass(cls):
        """Clones A (with a worktree), B, and C, writes the transcripts, and runs M1 to M4."""
        cls.a, cls.b, cls.c = Project(STEPS), Project(STEPS), Project(STEPS)
        cls.r1, cls.r3 = release_times(cls.a)
        assert cls.r3 - cls.r1 >= 9000, "the v0.2.0 window is too short for the fixture"
        cls.worktree = cls.a.tmp / "wordcount-wt"
        cls.a.git("worktree", "add", "-q", "-b", "troy-mode/wt", str(cls.worktree),
                  "origin/main")
        main_path, wt_path = worktree_paths(cls.a)[:2]
        slug = slug_of(main_path)
        cls.config = new_dir("digest-config")
        projects = cls.config / "projects"
        cls.folders = [Folder(projects / slug), Folder(projects / slug_of(wt_path)),
                       Folder(projects / f"{slug}--claude-worktrees-agent-x")]
        write_sessions(*cls.folders, cls.r1, cls.r3)
        write_others(projects, slug, slug_of(worktree_paths(cls.b)[0]), cls.r1)
        cls.common = common_dir(cls.a)
        write_file(cls.common, "troy-mode/retro/v0.2.0.md", "OLD DIGEST\r\n")
        write_file(cls.common, "troy-mode/retro/v0.2.0.json", '{"old": true}\r\n')
        cls.before = (cls.a.status_lines(), cls.worktree_status())
        cls.fakes = {name: gh_fakes(project) for name, project in
                     (("M1", cls.a), ("M4", cls.a), ("M2", cls.b), ("M3", cls.c))}
        runs = {
            "M1": lambda: run_retro(cls.a, "v0.2.0", "--digest", fakes=cls.fakes["M1"],
                                    config=cls.config, repo=cls.worktree),
            "M4": lambda: run_retro(cls.a, "v0.1.0", "--digest", fakes=cls.fakes["M4"],
                                    config=cls.config),
            "M2": lambda: run_retro(cls.b, "v0.2.0", "--digest", fakes=cls.fakes["M2"],
                                    config=cls.config, json_out=False,
                                    transcripts=[f.root for f in cls.folders]),
            "M3": lambda: run_retro(cls.c, "v0.2.0", fakes=cls.fakes["M3"], config=cls.config),
        }
        cls.outs = dict(zip(runs, parallel(lambda run: run(), list(runs.values()))))
        cls.expected = expected_lines(cls.r1, cls.r3)

    @classmethod
    def worktree_status(cls) -> list:
        """The worktree's ``git status --porcelain`` lines, sorted."""
        out = git(cls.worktree, "status", "--porcelain=v1", "--untracked-files=all")
        return sorted(line for line in out.splitlines() if line)

    # ------------------------------------------------------------ helpers

    def digest_of(self, name: str = "M1") -> dict:
        """A run's ``digest`` object, which must be there, with exit code 0."""
        report = self.report_of(self.outs[name], 0, "retro")
        self.assertIsInstance(report.get("digest"), dict, self.outs[name].describe())
        return report["digest"]

    def text_of(self, name: str = "M1") -> str:
        """A run's digest file's text, read from the path its report gives."""
        _, text = read_digest(self.digest_of(name)["path"])
        self.assertTrue(text, f"{name}: no digest file")
        return text

    def assert_section(self, name: str, text: str = "") -> None:
        """A v0.2.0 section's lines equal the expected ones, in order."""
        found = listed(text or self.text_of(), name)
        if name == "Commands that hung or hit their time limit":
            found = [line.replace('{"url":"https', '{"url": "https') for line in found]
        self.assertEqual(found, [norm(line) for line in self.expected[name]])

    # ------------------------------------------------------------ the report and the files

    def test_report_keys_and_counts(self):
        """``digest`` has the contract's keys: the paths, ``chars`` (the file's length),
        ``found``, 4 sessions, 5 role runs, nothing left out, and each kind's lines."""
        digest = self.digest_of()
        self.assertLessEqual(DIGEST_KEYS, set(digest), digest)
        self.assertTrue(Path(digest["path"]).is_absolute(), digest["path"])
        self.assertTrue(Path(digest["report_path"]).is_absolute(), digest["report_path"])
        self.assertTrue(same_path(digest["path"], self.common / "troy-mode/retro/v0.2.0.md"))
        self.assertTrue(same_path(digest["report_path"],
                                  self.common / "troy-mode/retro/v0.2.0.json"))
        self.assertEqual(digest["chars"], len(self.text_of()))
        self.assertEqual((digest["found"], digest["sessions"], digest["role_runs"],
                          digest["left_out"]), (True, 4, 5, 0))
        self.assertEqual(digest["lines"], dict(zip(KINDS, (5, 7, 5, 3, 3, 8, 4))))

    def test_file_is_under_the_common_git_folder(self):
        """Planted bug 16 "written under the working tree": run from A's worktree, the file is
        in A's common git folder, not in the worktree's own git folder, and neither working
        tree changes."""
        digest = self.digest_of()
        self.assertTrue((self.common / "troy-mode/retro/v0.2.0.md").is_file())
        own = Path(git(self.worktree, "rev-parse", "--absolute-git-dir").strip())
        self.assertFalse(same_path(own, self.common))
        self.assertFalse((own / "troy-mode" / "retro").exists())
        self.assertEqual((self.a.status_lines(), self.worktree_status()), self.before)
        for root in (self.a.root, self.worktree):
            found = [p for p in root.rglob("v0.2.0.*")
                     if ".git" not in p.relative_to(root).parts]
            self.assertEqual(found, [], digest)

    def test_file_is_utf8_lf_and_replaces_the_older_one(self):
        """Planted bug 16 "an older file is kept": the file is UTF-8 with LF line ends, starts
        with its heading, and holds no text of the older file."""
        data, text = read_digest(self.digest_of()["path"])
        self.assertNotIn(b"\r", data)
        self.assertTrue(text.startswith("# Sessions of v0.2.0\n"), text[:200])
        self.assertNotIn("OLD DIGEST", text)
        self.assertIn("全按推荐", text)

    def test_report_file_is_the_printed_report(self):
        """Planted bug 16 "the report's file missing, different from the printed JSON report,
        or holding the digest's text": ``<tag>.json`` beside the digest, UTF-8 with LF, is the
        object ``--json`` printed, ``digest`` included, and replaces the older file."""
        digest = self.digest_of()
        path = Path(digest["report_path"])
        self.assertTrue(path.is_file(), path)
        data = path.read_bytes()
        self.assertNotIn(b"\r", data)
        text = data.decode("utf-8")
        self.assertEqual(json.loads(text), self.outs["M1"].report)
        self.assertNotIn('"old"', text)
        for marker in TEXT_MARKERS + ("全按推荐",):
            self.assertNotIn(marker, text)

    def test_report_holds_no_digest_text(self):
        """Planted bug 18: neither the JSON output of M1 and M4 nor M1's report has a text of
        the digest; it holds the digest's path."""
        for name in ("M1", "M4"):
            report = self.report_of(self.outs[name], 0, "retro")
            dumped = json.dumps(report, ensure_ascii=False)
            with self.subTest(run=name):
                for marker in TEXT_MARKERS + ("全按推荐",):
                    self.assertNotIn(marker, self.outs[name].stdout)
                    self.assertNotIn(marker, dumped)

    def test_text_output_names_the_path(self):
        """Planted bug 18 in text output: one line ``digest    <path>`` with B's file, and no
        text of the digest."""
        out = self.outs["M2"]
        self.assert_exit(out, 0)
        lines = [line for line in out.stdout.splitlines() if line.startswith("digest")]
        self.assertEqual(len(lines), 1, out.describe())
        match = re.fullmatch(r"digest    (\S.*)", lines[0].rstrip())
        self.assertIsNotNone(match, lines[0])
        self.assertTrue(same_path(match.group(1), retro_dir(self.b) / "v0.2.0.md"), lines[0])
        for marker in TEXT_MARKERS:
            self.assertNotIn(marker, out.stdout)

    def test_transcripts_option_reads_only_the_named_folders(self):
        """``--transcripts``, given three times on clone B, reads A's three folders and not B's
        own: B's digest is A's, and B's report file names B's digest."""
        _, b_text = read_digest(retro_dir(self.b) / "v0.2.0.md")
        self.assertEqual(b_text, self.text_of())
        self.assertNotIn("Clone B's own folder.", b_text)
        report = json.loads((retro_dir(self.b) / "v0.2.0.json").read_bytes().decode("utf-8"))
        self.assertTrue(same_path(report["digest"]["path"], retro_dir(self.b) / "v0.2.0.md"))

    # ------------------------------------------------------------ the header and the shape

    def test_header(self):
        """The heading, the window's sentence from ``r1`` to ``r3``, and the Read line with 4
        sessions and 5 role runs (contract 3, "The header")."""
        header = header_lines(self.text_of())
        self.assertEqual(header[:2], ["# Sessions of v0.2.0",
                                      SENTENCE.format(start=clock(self.r1), end=clock(self.r3))])
        self.assertEqual(len(header), 3, header)
        self.assertRegex(header[2], r"^Read: 4 sessions, 5 role runs, \d+ other agents\.$")
        self.assertNotIn(NOT_FOUND, self.text_of())

    def test_sections_in_order(self):
        """The seven ``## `` headings in the contract's order, each with ``- `` lines or
        ``None.``, and no other heading but the title."""
        text = self.text_of()
        self.assertEqual(headings(text), ["# Sessions of v0.2.0"] + [f"## {s}" for s in SECTIONS])
        for name, lines in section_lines(text).items():
            with self.subTest(section=name):
                self.assertTrue(lines == ["None."] or all(line.startswith("- ") for line in lines),
                                lines)

    # ------------------------------------------------------------ the window

    def test_window_starts_after_the_previous_versions_release(self):
        """Planted bug 6: TE5 v0.1's run, which starts at ``r1``, and Troy's message at ``r1``
        are out; IF1 F02's run and Troy's message between ``r1`` and the patch v0.1.1 are in;
        TE5's refusal after ``r1`` is in, by its own time."""
        text = self.text_of()
        runs = listed(text, "Role runs")
        self.assertFalse([line for line in runs if "| TE5 |" in line], runs)
        self.assertTrue([line for line in runs if "| IF1 | F02 |" in line], runs)
        troys = listed(text, "Troy's messages")
        self.assertNotIn("At the release commit.", text)
        self.assertNotIn("Plan v0.1's release.", text)
        self.assertIn(norm(f"- {clock(self.r1 + 20)} | Start v0.2 with F02."), troys)
        self.assertTrue([line for line in listed(text, "Refused tool calls")
                         if "Test Engineer TE5 v0.1" in line])
        self.assertNotIn("an old refusal", text)

    def test_window_ends_at_the_tags_release(self):
        """Planted bug 7: Troy's message at ``r3`` is in; the message, the CR2 run, its refusal,
        and the usage-limit stop after ``r3`` are out."""
        text = self.text_of()
        self.assertIn(norm(f"- {clock(self.r3)} | Tag v0.2.0 when ready."),
                      listed(text, "Troy's messages"))
        for later in ("After the tag.", "| CR2 |", "a late refusal", "resets 9pm"):
            self.assertNotIn(later, text)

    def test_role_run_of_a_later_session_is_in(self):
        """Planted bug 1: the runs of S2 (in the worktree's folder) and S3 (in the desktop app's
        folder), later sessions than S0 that opened the version, are listed."""
        runs = listed(self.text_of(), "Role runs")
        for words in ("| DV2 | F02 |", "| Test Engineer | ? | ? |", "| CR1 | F02 |"):
            self.assertTrue([line for line in runs if words in line], (words, runs))

    def test_other_projects_are_not_read(self):
        """Planted bug 2: ``<slug>-other`` and ``<slug>2--claude-worktrees-y`` belong to other
        projects, and B's folder to another clone: none of their texts or runs is in."""
        text = self.text_of()
        for marker in OTHER_MARKERS:
            self.assertNotIn(marker, text)
        self.assertEqual(self.digest_of()["sessions"], 4)

    # ------------------------------------------------------------ the lines

    def test_role_run_lines(self):
        """Planted bugs 1, 19, 20, and 21: each run's start, role, task, item, the last
        ``Result:`` (TM1's second report; DV2's only in ``SubagentHandback``; none for the
        TE run), the rounded minutes, the cost with the helpers (DV2: $1.25 + $0.40 + $0.10),
        ``at least`` with an unpriced message, and only the failing checks, cut to 120."""
        self.assert_section("Role runs")

    def test_refused_lines(self):
        """Planted bug 11: the three hook prefixes without ``<event>:<tool> hook error:``, the
        three permission texts (``Reason:``'s text, else the whole, collapsed and cut to 200),
        ``?`` for an unknown tool, ``agent`` and a role run as ``<who>``; not the result
        without ``is_error`` or the ordinary error."""
        self.assert_section("Refused tool calls")

    def test_hung_lines(self):
        """Planted bug 12: the time-limit texts on the first line, Python's banner, the
        command's first line, a ``pattern``, the input as JSON, and the command cut to 200;
        not the error that timed out on its second line, the banner after 1,200 characters, or
        ``Exit code 1``."""
        self.assert_section("Commands that hung or hit their time limit")

    def test_stop_lines(self):
        """Planted bug 13: the usage-limit stop, the compaction with ``167,432``, and the
        compaction with no ``preTokens`` as ``?``; not the server error."""
        self.assert_section("Usage-limit stops and compactions")

    def test_troy_lines(self):
        """Planted bug 10: Troy's messages, the slash commands as ``X args``, and the text
        block; not the sidechain record, ``isMeta``, ``isCompactSummary``, the tool result, a
        command's output, or the system reminder."""
        self.assert_section("Troy's messages")

    def test_troy_message_cut_to_200(self):
        """Planted bug 9: the long message, collapsed, is cut to its first 200 characters."""
        troys = listed(self.text_of(), "Troy's messages")
        line = next((item for item in troys if item.startswith(f"- {clock(at(self.r1, 9))} |")),
                    None)
        self.assertIsNotNone(line, troys)
        self.assertEqual(line.split(" | ", 1)[1], collapse(LONG_TROY)[:200])

    def test_wait_lines(self):
        """Planted bug 15: each wait with its comment's time, PR, ID or ``unlisted``, hours
        (``?`` with no end), and its heading cut to 200; not #22's, outside the range."""
        self.assert_section("Waits for Troy")

    def test_finding_lines(self):
        """Planted bug 14: the numbered lines before ``Outside this PR:``, grouped and
        ungrouped, each cut to 200; not the line after the block or the approving review's."""
        self.assert_section("Review findings")

    def test_first_version_has_no_start(self):
        """v0.1.0 has no previous version: ``the start`` to ``r1``, Troy's messages up to and
        at ``r1``, and the TE5 run that starts at ``r1``."""
        text = self.text_of("M4")
        header = header_lines(text)
        self.assertEqual(header[:2], ["# Sessions of v0.1.0",
                                      SENTENCE.format(start="the start", end=clock(self.r1))])
        self.assertEqual(listed(text, "Troy's messages"),
                         [norm(f"- {clock(self.r1 - 600)} | Plan v0.1's release."),
                          norm(f"- {clock(self.r1)} | At the release commit.")])
        self.assertEqual(listed(text, "Role runs"),
                         [norm(f"- {clock(self.r1)} | Test Engineer | TE5 | v0.1 | done | 0 min | "
                               "$0.20 | failed checks: none")])

    # ------------------------------------------------------------ gh, and without --digest

    def test_gh_calls_only_read(self):
        """Planted bug 5: every gh call of M1, M2, and M4 is a read; no comment, issue, edit,
        or ``gh api`` with another method."""
        self.digest_of()
        for name in ("M1", "M2", "M4"):
            self.assert_exit(self.outs[name], 0)
            calls = self.fakes[name].gh_argvs()
            with self.subTest(run=name):
                self.assertTrue(calls)
                self.assertEqual([argv for argv in calls if not is_read(argv)], [])

    def test_gh_calls_are_retros(self):
        """Planted bug 5: M1's gh calls are those of retro without ``--digest`` (M3); a call
        made twice counts once, since reading a PR again still only reads."""
        self.digest_of()
        self.assertEqual(sorted(set(map(json.dumps, self.fakes["M1"].gh_argvs()))),
                         sorted(set(map(json.dumps, self.fakes["M3"].gh_argvs()))))

    def test_without_digest_the_rest_of_the_report_is_unchanged(self):
        """With ``--digest``, the report is retro's report plus ``digest``."""
        self.digest_of()
        report = {k: v for k, v in self.outs["M1"].report.items() if k != "digest"}
        self.assertEqual(report, self.report_of(self.outs["M3"], 0, "retro"))

    def test_without_digest_no_key_and_no_file(self):
        """Planted bug 16 "a file without ``--digest``": M3's report has no ``digest`` and C has
        no digest or report file. Passes on ``fbdacea`` by design: it must stay so."""
        report = self.report_of(self.outs["M3"], 0, "retro")
        self.assertNotIn("digest", report)
        self.assertFalse((common_dir(self.c) / "troy-mode" / "retro").exists())
        self.assertEqual(list(self.c.root.rglob("v0.2.0.*")), [])


if __name__ == "__main__":
    unittest.main()
