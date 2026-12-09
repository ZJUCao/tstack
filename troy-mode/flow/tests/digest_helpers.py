"""Shared fixtures for step S9's ``retro --digest`` tests (S9 contract sections 1 to 5 and 7).

The history: v0.1.0, then one note commit, the patch v0.1.1, 170 more note commits (so the
v0.2.0 window is three hours long), F02's six stages, and v0.2.0. Every commit of
``flow_helpers`` lands on a whole minute, and every transcript record here lands 5 to 25
seconds after one, so a time written ``YYYY-MM-DD HH:MM`` is the same whether the engine cuts
or rounds the seconds. Times are given as minutes after v0.1.0's release commit (``r1``):
``at(r1, m, s)`` is ``r1 + 60 m + s``.

The transcript writer, the record builders, and the price table follow the shapes of
``test_costs.py`` (tstack issue #74's interface note). Every run sets ``CLAUDE_CONFIG_DIR`` to a
scratch folder and ``TROY_MODE_PRICES`` to this module's table, so no test reads Troy's real
transcripts or prices. In the test table 1,000 Opus 5.5 output tokens cost one cent, and
``claude-x-9`` has no price.

The fake gh serves four merged PRs with comments: #31 (F02 stage 1), #34 (stage 4), and #35
(stage 5) in v0.2.0's range, and #22 (F01 stage 2) in v0.1.0's. ``GH_WAITS`` and
``GH_FINDINGS`` are the digest lines they give for v0.2.0 (contract 3, sections 4 and 7).
"""

from __future__ import annotations

import itertools
import json
import re
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping, Optional, Sequence

from flow_helpers import (
    F01, F02, LOGIN, Fakes, Outcome, Project, accepted_plan_files, base_files, base_step,
    commit_time, merged_pr, new_dir, release_step, run_engine, stages, step, subject_commits,
    version_tests_step,
)

OPUS = "claude-opus-5-5"
UNPRICED = "claude-x-9"
CENT = 1000  # Opus output tokens that cost one cent in the test table
PRICES_TOML = """\
as_of = "2026-01-02"
source = "https://example.com/pricing"
web_search = 0.05

[models."claude-opus-5-5"]
input = 1.00
output = 10.00
cache_read = 0.10
cache_write_5m = 2.00
cache_write_1h = 4.00
"""
TEST_PRICES = new_dir("digest-prices") / "prices.toml"
TEST_PRICES.write_bytes(PRICES_TOML.encode("utf-8"))

IF = "tstack:troy-interface-designer"
TM = "tstack:troy-test-manager"
DV = "tstack:troy-developer"
TE = "tstack:troy-test-engineer"
CR = "tstack:troy-code-reviewer"
AR = "tstack:troy-architect"

F02V2 = replace(F02, version="v0.2")
NOTES = 170
STEPS = ([base_step(base_files((F01, F02V2)))] + stages(F01, 6)
         + [version_tests_step("v0.1"),
            release_step("v0.1.0", accepted_plan_files("v0.1", ["F01"], ["v0.1.0"])),
            step("[docs] Note 0", {"notes/0.md": "# Note 0\n"}),
            release_step("v0.1.1", accepted_plan_files("v0.1", ["F01"], ["v0.1.0", "v0.1.1"]),
                         tags=["v0.1.0", "v0.1.1"])]
         + [step(f"[docs] Note {n}", {f"notes/{n}.md": f"# Note {n}\n"})
            for n in range(1, NOTES + 1)]
         + stages(F02V2, 6)
         + [version_tests_step("v0.2"),
            release_step("v0.2.0", accepted_plan_files("v0.2", ["F02"], ["v0.2.0"]),
                         tags=["v0.1.0", "v0.1.1", "v0.2.0"]),
            step("[docs] Explain the release in the README",
                 {"README.md": "# wordcount\n\nReleased.\n"})])

# The digest's sections, in order (contract 3), and the report's keys for their lines.
SECTIONS = ("Role runs", "Refused tool calls", "Commands that hung or hit their time limit",
            "Waits for Troy", "Usage-limit stops and compactions", "Troy's messages",
            "Review findings")
KINDS = ("role_runs", "refused", "hung", "waits", "stops", "troy", "findings")
DIGEST_KEYS = {"path", "report_path", "chars", "found", "sessions", "role_runs", "left_out",
               "lines"}
SENTENCE = ("The version's sessions from the transcripts on this PC, {start} to {end}, for "
            "`reflect` at the retrospective. This file stays on this PC and is never posted.")
NOT_FOUND = "No transcript of this project was found on this PC."
# gh calls that only read (contract 5): a digest run may make these and no other.
READS = (("pr", "list"), ("pr", "view"), ("issue", "list"), ("issue", "view"), ("run", "list"),
         ("run", "view"), ("label", "list"), ("repo", "view"), ("release", "list"))

_IDS = itertools.count(1)


# ------------------------------------------------------------------ times

def at(r1: int, minutes: int, seconds: int = 10) -> int:
    """A time ``minutes`` minutes and ``seconds`` seconds after ``r1``."""
    return r1 + 60 * minutes + seconds


def iso(seconds: float) -> str:
    """A transcript timestamp, ``YYYY-MM-DDTHH:MM:SS.000Z``, in UTC."""
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def gh_time(seconds: float) -> str:
    """One of gh's times, ``YYYY-MM-DDTHH:MM:SSZ``, in UTC."""
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def clock(seconds: float) -> str:
    """A time as the digest writes it, ``YYYY-MM-DD HH:MM`` in UTC (contract 3)."""
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%d %H:%M")


def release_times(project: Project) -> tuple[int, int]:
    """The commit times of v0.1.0's and v0.2.0's release commits on ``origin/main``."""
    shas = subject_commits(project)
    return (commit_time(project, shas["[docs] Release v0.1.0"]),
            commit_time(project, shas["[docs] Release v0.2.0"]))


# ------------------------------------------------------------------ records

def _uuid() -> str:
    return f"u-{next(_IDS):06d}"


def usage(cents: int = 0) -> dict:
    """A message's usage: output tokens that cost ``cents`` in the test table."""
    return {"input_tokens": 0, "output_tokens": cents * CENT, "cache_read_input_tokens": 0,
            "cache_creation_input_tokens": 0, "service_tier": "standard"}


def user(when: float, content, **extra) -> dict:
    """A ``user`` record with the content given: a string or a list of blocks."""
    record = {"type": "user", "timestamp": iso(when), "uuid": _uuid(),
              "message": {"role": "user", "content": content}}
    record.update(extra)
    return record


def troy(when: float, text: str, blocks: bool = False, **extra) -> dict:
    """A message typed in the main session, as a string or as one text block."""
    return user(when, [{"type": "text", "text": text}] if blocks else text, **extra)


def slash(when: float, name: str, args: str) -> dict:
    """The record of a slash command, as Claude Code writes it."""
    return user(when, f"<command-message>{name.lstrip('/')} is running</command-message>\n"
                      f"<command-name>{name}</command-name>\n<command-args>{args}</command-args>")


def tool_result(when: float, tool_id: str, text: str, is_error: Optional[bool] = True) -> dict:
    """A ``user`` record holding one tool result; ``is_error`` None leaves the key out."""
    block = {"type": "tool_result", "tool_use_id": tool_id, "content": text}
    if is_error is not None:
        block["is_error"] = is_error
    return user(when, [block])


def assistant(when: float, blocks: Sequence[dict], cents: Optional[int] = None,
              model: str = OPUS, **extra) -> dict:
    """An ``assistant`` record; with ``cents`` its message has usage and is priced."""
    message = {"id": f"msg_{next(_IDS):06d}", "type": "message", "role": "assistant",
               "model": model, "content": list(blocks)}
    if cents is not None:
        message["usage"] = usage(cents)
    record = {"type": "assistant", "timestamp": iso(when), "uuid": _uuid(), "message": message}
    record.update(extra)
    return record


def say(when: float, text: str, cents: Optional[int] = None, model: str = OPUS) -> dict:
    """An assistant text message."""
    return assistant(when, [{"type": "text", "text": text}], cents, model)


def tool_call(when: float, tool_id: str, name: str, tool_input: Mapping) -> dict:
    """An assistant record with one ``tool_use`` block and no usage."""
    return assistant(when, [{"type": "tool_use", "id": tool_id, "name": name,
                             "input": dict(tool_input)}])


def handback(when: float, message: str) -> dict:
    """A role run's report in a ``SubagentHandback`` call."""
    return tool_call(when, f"toolu_hb{next(_IDS):06d}", "SubagentHandback", {"message": message})


def api_error(when: float, text: str, error: str) -> dict:
    """An API error record such as a usage-limit stop (``error`` ``rate_limit``)."""
    record = assistant(when, [{"type": "text", "text": text}], None, "<synthetic>",
                       isApiErrorMessage=True, error=error)
    record["message"]["usage"] = usage(0)
    return record


def compaction(when: float, trigger: str, pre_tokens: Optional[int]) -> dict:
    """A ``compact_boundary`` record; ``pre_tokens`` None leaves ``preTokens`` out."""
    meta = {"trigger": trigger}
    if pre_tokens is not None:
        meta["preTokens"] = pre_tokens
    return {"type": "system", "subtype": "compact_boundary", "timestamp": iso(when),
            "uuid": _uuid(), "content": "Conversation compacted", "level": "info",
            "compactMetadata": meta}


def brief(task: Optional[str], item: Optional[str], title: str = "Counts lines") -> str:
    """A role run's first message in the brief's format; None leaves a line out."""
    lines = []
    if task is not None:
        lines.append(f"Task: {task}, Do the stage's work.")
    if item is not None:
        lines.append(f"Item: {item}, {title}")
    lines += ["Read first:", "- docs/requirements.md", "Input: None", "Round: None",
              "Checks to run: None"]
    return "\n".join(lines) + "\n"


class Folder:
    """One project transcript folder: ``<session ID>.jsonl`` files and their subagents."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _write(path: Path, records: Sequence, defaults: Mapping) -> None:
        lines = []
        for record in records:
            record = dict(record)
            for key, value in defaults.items():
                record.setdefault(key, value)
            lines.append(json.dumps(record, ensure_ascii=False))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))

    def session(self, sid: str, *records: dict) -> Path:
        """Writes the main session's file ``<sid>.jsonl``."""
        path = self.root / f"{sid}.jsonl"
        self._write(path, records, {"sessionId": sid, "isSidechain": False})
        return path

    def agent(self, sid: str, aid: str, agent_type: str, *records: dict,
              parent: Optional[str] = None) -> Path:
        """Writes a subagent's ``agent-<aid>.jsonl`` and ``agent-<aid>.meta.json``."""
        folder = self.root / sid / "subagents"
        path = folder / f"agent-{aid}.jsonl"
        self._write(path, records, {"sessionId": sid, "isSidechain": True, "agentId": aid})
        meta = {"agentType": agent_type, "description": "A task",
                "spawnDepth": 1 if parent is None else 2}
        if parent is not None:
            meta["parentAgentId"] = parent
        (folder / f"agent-{aid}.meta.json").write_bytes(json.dumps(meta).encode("utf-8"))
        return path


def slug_of(path_text: str) -> str:
    """A transcript folder's name: every character but an ASCII letter or digit made ``-``."""
    return re.sub(r"[^A-Za-z0-9]", "-", path_text)


def worktree_paths(project: Project) -> list:
    """The paths ``git worktree list --porcelain`` prints, the main checkout first."""
    out = project.git("worktree", "list", "--porcelain")
    return [line[len("worktree "):] for line in out.splitlines() if line.startswith("worktree ")]


def empty_config() -> Path:
    """A ``CLAUDE_CONFIG_DIR`` whose ``projects`` folder is empty."""
    folder = new_dir("digest-config")
    (folder / "projects").mkdir()
    return folder


# ------------------------------------------------------------------ gh

FINDING_LONG = "Naming: " + ("abcdefghij" * 25)[:242]  # 250 characters, no space near 200
HEADING_LONG = "Waiting for Troy: " + ("klmnopqrst" * 25)[:232]  # 250 characters
ARCH_HEADING = "Architect review, round 1: changes-requested"
TM_HEADING = "Test Manager review, round 1: changes-requested"


def gh_fakes(project: Project, fail: bool = False) -> Fakes:
    """The fake gh with the four merged PRs and their comments (module docstring)."""
    r1, _ = release_times(project)
    shas = subject_commits(project)

    def entry(number: int, title: str, merged_at: Optional[float]) -> dict:
        found = merged_pr(number, title, shas[title])
        if merged_at is not None:
            found["mergedAt"] = gh_time(merged_at)
        return found

    def comment(when: float, body: str) -> dict:
        return {"author": {"login": LOGIN}, "body": body, "createdAt": gh_time(when)}

    merged = [entry(22, F01.title(2), r1 - 2000), entry(31, F02V2.title(1), at(r1, 160)),
              entry(34, F02V2.title(4), at(r1, 160)), entry(35, F02V2.title(5), None)]
    comments = {
        22: [comment(r1 - 3000, "Code Reviewer review, round 1: changes-requested\n\n"
                                "1. R05: src/wordcount/f01.py:3, add a doc comment."),
             comment(r1 - 2900, "Waiting for Troy: approve PR 2 of F01\n\nWait: W3"),
             comment(r1 - 2300, "Approved.")],
        31: [comment(at(r1, 100), f"{ARCH_HEADING}\n\n"
                                  "1. R05: docs/design.md:3, name the owner.\n"
                                  "2. The design does not say what an empty file gives.\n\n"
                                  "Outside this PR:\n- F03: move the config reader.\n"
                                  "3. R07: a finding after the block."),
             comment(at(r1, 101), "Waiting for Troy: approve PR 1 of F02\n\nWait: W3"),
             comment(at(r1, 101) + 2700, "Approved. Go on.")],
        34: [comment(at(r1, 105), f"{TM_HEADING}\n\n1. Coverage: F02-T03 has no test.\n"
                                  f"2. {FINDING_LONG}"),
             comment(at(r1, 106), "Code Reviewer review, round 1: approved\n\n"
                                  "1. R08: a minor note on naming."),
             comment(at(r1, 107), "Escalation: the tests and the design disagree\n\nWait: W7"),
             comment(at(r1, 107) + 1200, "Answer from Troy: follow the design.")],
        35: [comment(at(r1, 110), "Developer attempt 1: failed\n\nruff: 3 errors"),
             comment(at(r1, 111), HEADING_LONG)],
    }
    return Fakes(merged=merged, comments=comments, fail=fail)


def gh_waits(r1: int) -> list:
    """The ``Waits for Troy`` lines of v0.2.0 (contract 3, section 4)."""
    return [f"- {clock(at(r1, 101))} | PR #31 | W3 | 0.75 hours | "
            "Waiting for Troy: approve PR 1 of F02",
            f"- {clock(at(r1, 107))} | PR #34 | W7 | 0.33 hours | "
            "Escalation: the tests and the design disagree",
            f"- {clock(at(r1, 111))} | PR #35 | unlisted | ? hours | {HEADING_LONG[:200]}"]


def gh_findings(r1: int) -> list:
    """The ``Review findings`` lines of v0.2.0 (contract 3, section 7)."""
    return [f"- {clock(at(r1, 100))} | PR #31 | {ARCH_HEADING} | "
            "R05: docs/design.md:3, name the owner.",
            f"- {clock(at(r1, 100))} | PR #31 | {ARCH_HEADING} | "
            "The design does not say what an empty file gives.",
            f"- {clock(at(r1, 105))} | PR #34 | {TM_HEADING} | Coverage: F02-T03 has no test.",
            f"- {clock(at(r1, 105))} | PR #34 | {TM_HEADING} | {FINDING_LONG[:200]}"]


# ------------------------------------------------------------------ running

def run_retro(project: Project, tag: str, *options: str, fakes: Fakes, config: Path,
              transcripts: Sequence[Path] = (), json_out: bool = True,
              repo: Optional[Path] = None) -> Outcome:
    """Runs ``troy_flow.py retro --tag <tag> <options> [--transcripts <f>]... --repo <r>``.

    Args:
        project: The clone; the run starts in its parent folder.
        tag: The tag.
        *options: More options, such as ``--digest``.
        fakes: The fakes first on the PATH.
        config: ``CLAUDE_CONFIG_DIR``.
        transcripts: Folders passed with ``--transcripts``, in order.
        json_out: Whether to pass ``--json``.
        repo: The ``--repo`` folder; default the clone's root.

    Returns:
        The outcome, with the parsed report when ``--json`` is given.
    """
    args = ["retro", "--tag", tag, *options]
    for folder in transcripts:
        args += ["--transcripts", str(folder)]
    args += ["--repo", str(repo or project.root)]
    if json_out:
        args.append("--json")
    return run_engine(args, project.tmp, fakes, {"CLAUDE_CONFIG_DIR": str(config),
                                                  "TROY_MODE_PRICES": str(TEST_PRICES)})


def common_dir(project: Project) -> Path:
    """The clone's common git folder."""
    return Path(project.git("rev-parse", "--path-format=absolute",
                            "--git-common-dir").strip())


def retro_dir(project: Project) -> Path:
    """``<common git folder>/troy-mode/retro`` (contract 1)."""
    return common_dir(project) / "troy-mode" / "retro"


def is_read(argv: Sequence[str]) -> bool:
    """Whether a gh call only reads: a listed read, or ``gh api`` with no method but GET."""
    if tuple(argv[:2]) in READS:
        return True
    if argv[:1] == ["api"]:
        methods = [argv[i + 1].upper() for i, word in enumerate(argv[:-1])
                   if word in ("-X", "--method")]
        return all(method == "GET" for method in methods) and not any(
            word in ("-f", "-F", "--field", "--raw-field", "--input") for word in argv)
    return False


# ------------------------------------------------------------------ reading

def norm(line: str) -> str:
    """A line with each run of spaces made one and no trailing space.

    The contract fixes the words of each line but not whether a reason keeps the space after
    ``hook error:``, so lines are compared this way. Tabs and line breaks are kept: a reason
    whose whitespace runs were not made single spaces still fails.
    """
    return re.sub(r" {2,}", " ", line).rstrip()


def read_digest(path) -> tuple[bytes, str]:
    """A digest file's bytes and its text, or empty ones when it is missing."""
    path = Path(path)
    if not path.is_file():
        return b"", ""
    data = path.read_bytes()
    return data, data.decode("utf-8")


def header_lines(text: str) -> list:
    """The non-blank lines before the first ``## `` heading, with ``norm``."""
    found = []
    for line in text.split("\n"):
        if line.startswith("## "):
            break
        if line.strip():
            found.append(norm(line))
    return found


def headings(text: str) -> list:
    """Every line that starts with ``#``, in order."""
    return [line.rstrip() for line in text.split("\n") if line.startswith("#")]


def section_lines(text: str) -> dict:
    """Each section's non-blank lines with ``norm``, by its name; ``None.`` is kept as is."""
    found, current = {}, None
    for line in text.split("\n"):
        if line.startswith("## "):
            current = line[3:].strip()
            found[current] = []
        elif current is not None and line.strip():
            found[current].append(norm(line))
    return found


def listed(text: str, name: str) -> list:
    """A section's ``- `` lines; [] for ``None.``."""
    lines = section_lines(text).get(name, [])
    return [] if lines == ["None."] else lines
