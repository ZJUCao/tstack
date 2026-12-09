"""digest: a version's sessions for `reflect` at the retrospective (F17 design 8.2, D166).

`retro --digest` writes it from the transcripts that `costs` finds (F07 D264):
one line per role run, each refused tool call, each command that hung, each
wait for Troy, each usage-limit stop and compaction, each of Troy's messages,
and the first line of each review finding. It holds at most 200,000
characters, and the oldest lines give way to counts past that. It stays in the
common git folder, `troy-mode/retro/<tag>.md`, beside retro's JSON report,
`<tag>.json`, which `reflect`'s reviewers read too, and neither is ever posted.
"""

import datetime
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import costs

LIMIT = 200_000
KINDS = ("role_runs", "refused", "hung", "waits", "stops", "troy", "findings")
HEADINGS = {"role_runs": "Role runs", "refused": "Refused tool calls",
            "hung": "Commands that hung or hit their time limit", "waits": "Waits for Troy",
            "stops": "Usage-limit stops and compactions", "troy": "Troy's messages",
            "findings": "Review findings"}
NAMES = {"role_runs": "role runs", "refused": "refused tool calls", "hung": "hung commands",
         "waits": "waits", "stops": "stops", "troy": "messages from Troy",
         "findings": "review findings"}
NOT_FOUND = "No transcript of this project was found on this PC."
_CUT = 200
_HOOK = re.compile(r"^(?:PreToolUse|PostToolUse|PermissionRequest):\S* hook error:\s*")
_PERMISSION = ("Permission for this action was denied", "Permission to use",
               "The user doesn't want to proceed")
_HANG = re.compile(r"(?i)\b(?:timed out after|did not complete within)\b")
_BANNER = 'Type "help", "copyright", "credits" or "license"'
_FAILED = re.compile(r"(?i)\bfail(?:s|ed|ing|ure|ures)?\b")
_RESULT = re.compile(r"^Result:[ \t]*(\S+)", re.M)
_TASK = re.compile(r"^Task:[ \t]*([^,\n]*)", re.M)
_FIELD = re.compile(r"^(?:Summary|Findings|Question|Changed files|Tests|Result):")
_COMMAND = re.compile(r"<command-name>(.*?)</command-name>", re.S)
_ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.S)
_SPACE = re.compile(r"\s+")


@dataclass
class Line:
    """One line of the digest, before it is written.

    Attributes:
        kind: Its section, one of KINDS.
        moment: Its time, or None when unknown.
        text: The line after its time.
        order: The order in which it was read.
    """

    kind: str
    moment: datetime.datetime | None
    text: str
    order: int = 0


@dataclass
class Found:
    """The digest's lines and its counts as they are read."""

    lines: list[Line] = field(default_factory=list)

    def add(self, kind: str, moment, text: str) -> None:
        """Adds one line, in reading order."""
        self.lines.append(Line(kind, moment, text, len(self.lines)))


def _plain(text: str) -> str:
    """A text on one line, its whitespace runs made single spaces, cut to 200 characters."""
    return _SPACE.sub(" ", text or "").strip()[:_CUT]


def _clock(moment: datetime.datetime | None) -> str:
    """A time in UTC to the minute, or "?" when unknown."""
    if moment is None:
        return "?"
    return moment.astimezone(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")


def _inside(moment, start, end) -> bool:
    """Tells whether a time lies in the window: after its start, up to its end."""
    return moment is not None and (start is None or moment > start) and \
        (end is None or moment <= end)


def _result_text(content) -> str:
    """The text of a tool result's content: a string or a list of text blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(b.get("text", "")) for b in content
                         if isinstance(b, dict) and b.get("type", "text") == "text")
    return ""


def _first_line(text: str) -> str:
    """The first line of a text, without its line end."""
    return (text or "").split("\n", 1)[0].rstrip("\r").strip()


def refusal(text: str) -> tuple[str, str] | None:
    """The kind and reason of a refused tool call, from an error result's text, or None."""
    text = (text or "").lstrip()
    hook = _HOOK.match(text)
    if hook:
        return "hook", _plain(text[hook.end():])
    if text.startswith(_PERMISSION):
        _, sep, reason = text.partition("Reason: ")
        return "permission", _plain(reason if sep else text)
    return None


def is_hang(text: str) -> bool:
    """Tells whether a tool result shows a command that hung or hit its time limit."""
    return bool(_HANG.search(_first_line(text))) or _BANNER in (text or "")[:1000]


def _command(tool: dict | None) -> str:
    """The first line of a tool call's command, else its pattern, else its input as JSON."""
    data = (tool or {}).get("input")
    data = data if isinstance(data, dict) else {}
    for key in ("command", "pattern"):
        if isinstance(data.get(key), str):
            return _first_line(data[key])[:_CUT]
    return _first_line(json.dumps(data, ensure_ascii=False))[:_CUT]


def troy_text(content) -> str | None:
    """Troy's words in a session's user record, or None when the record is not Troy's."""
    if isinstance(content, list):
        if any(not isinstance(b, dict) or b.get("type") != "text" for b in content):
            return None
        content = "\n".join(str(b.get("text", "")) for b in content)
    if not isinstance(content, str):
        return None
    name = _COMMAND.search(content)
    if name:
        args = _ARGS.search(content)
        content = f"{name.group(1).strip()} {args.group(1).strip() if args else ''}"
    elif content.lstrip().startswith("<"):
        return None
    text = _plain(content)
    return text or None


def _report(texts: list[str]) -> str | None:
    """The run's report: the last of its texts with a `Result:` line."""
    return next((t for t in reversed(texts) if _RESULT.search(t)), None)


def _failed_checks(report: str) -> list[str]:
    """The lines of a report's Checks field that say a check failed."""
    lines = report.replace("\r\n", "\n").split("\n")
    start = next((i for i, line in enumerate(lines) if line.startswith("Checks:")), None)
    if start is None:
        return []
    found = []
    first = lines[start][len("Checks:"):]
    for line in [first, *lines[start + 1:]]:
        if _FIELD.match(line):
            break
        if _FAILED.search(line):
            found.append(line.strip()[:120])
    return found


def _read(path: Path):
    """The records of a transcript file, each a dict; a line that is not JSON is skipped."""
    try:
        handle = path.open(encoding="utf-8", errors="replace")
    except OSError:
        return
    with handle:
        for line in handle:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict):
                yield record


def _events(path: Path, who: str, main: bool, window, found: Found, texts: list[str]) -> None:
    """Adds one transcript file's refused calls, hangs, stops, and Troy's messages.

    Args:
        path: The .jsonl file.
        who: Who its records are: "main session", a role run, or "agent".
        main: A session file, whose sidechain records are another agent's.
        window: The (start, end) of the version.
        found: The lines so far.
        texts: Gets the file's assistant texts and handback messages, for its report.
    """
    tools: dict[str, dict] = {}
    for record in _read(path):
        moment = costs.when(record["timestamp"]) if record.get("timestamp") else None
        mine = "agent" if main and record.get("isSidechain") else who
        kind = record.get("type")
        message = record.get("message") if isinstance(record.get("message"), dict) else {}
        content = message.get("content")
        if kind == "assistant":
            for block in content if isinstance(content, list) else []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    tools[str(block.get("id"))] = block
                    data = block.get("input") if isinstance(block.get("input"), dict) else {}
                    if block.get("name") == "SubagentHandback" and isinstance(
                            data.get("message"), str):
                        texts.append(data["message"])
                elif block.get("type") == "text":
                    texts.append(str(block.get("text", "")))
            if record.get("isApiErrorMessage") and record.get("error") == "rate_limit" \
                    and _inside(moment, *window):
                words = " ".join(str(b.get("text", "")) for b in content or []
                                 if isinstance(b, dict) and b.get("type") == "text") \
                    if isinstance(content, list) else str(content or "")
                found.add("stops", moment, f"{mine} | usage limit: {_plain(words)}")
        elif kind == "system" and record.get("subtype") == "compact_boundary":
            if _inside(moment, *window):
                meta = record.get("compactMetadata")
                meta = meta if isinstance(meta, dict) else {}
                tokens = meta.get("preTokens")
                count = f"{tokens:,}" if isinstance(tokens, int) else "?"
                found.add("stops", moment,
                          f"{mine} | compaction: {meta.get('trigger') or '?'}, {count} tokens before")
        elif kind == "user" and _inside(moment, *window):
            _user(record, content, moment, mine, main, tools, found)


def _user(record: dict, content, moment, who: str, main: bool, tools: dict,
          found: Found) -> None:
    """Adds one user record's tool results, or Troy's message."""
    if isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result"
                                         for b in content):
        for block in content:
            if not isinstance(block, dict) or block.get("type") != "tool_result":
                continue
            text = _result_text(block.get("content"))
            tool = tools.get(str(block.get("tool_use_id")))
            name = str(tool.get("name")) if tool else "?"
            refused = refusal(text) if block.get("is_error") is True else None
            if refused:
                found.add("refused", moment, f"{who} | {name} | {refused[0]}: {refused[1]}")
            if is_hang(text):
                found.add("hung", moment, f"{who} | {name} | {_command(tool)} | "
                                          f"{_first_line(text)[:_CUT]}")
        return
    if not main or record.get("isSidechain") or record.get("isMeta") \
            or record.get("isCompactSummary"):
        return
    words = troy_text(content)
    if words:
        found.add("troy", moment, words)


def _run_line(agent: costs.Agent, helpers: list[costs.Agent], prices: dict,
              texts: list[str]) -> str:
    """The line of one role run."""
    task = _TASK.search(agent.transcript.first_text)
    task = (task.group(1).strip() if task else "") or "?"
    report = _report(texts)
    result = _RESULT.findall(report)[-1] if report else "no report"
    start, end = agent.transcript.start, agent.transcript.end
    minutes = int((end - start).total_seconds() / 60 + 0.5) if start and end else 0
    messages = [m for a in [agent, *helpers] for m in a.transcript.messages]
    values = [costs.price(prices, m) for m in messages]
    cost = sum(v for v in values if v is not None)
    money = f"${cost:,.2f}" if all(v is not None for v in values) else f"at least ${cost:,.2f}"
    checks = "; ".join(_failed_checks(report)) if report else ""
    return (f"{agent.role} | {task} | {agent.item or '?'} | {result} | {minutes} min | {money} | "
            f"failed checks: {checks or 'none'}")


def _who(agent: costs.Agent) -> str:
    """Who a role run's records are: its role, task, and item."""
    task = _TASK.search(agent.transcript.first_text)
    task = (task.group(1).strip() if task else "") or "?"
    return f"{agent.role} {task} {agent.item or '?'}"


def _sessions(repo, given: list[str] | None, window, found: Found, prices: dict) -> dict:
    """Reads the project's transcripts and adds their lines; returns what was read."""
    sessions, agents = [], []
    for folder in costs.folders(repo, given):
        found_sessions, found_agents = costs.read_folder(folder)
        sessions += found_sessions
        agents += found_agents
    for path, transcript in sessions:
        if _overlaps(transcript, window):
            _events(path, "main session", True, window, found, [])
    runs = others = 0
    for agent in agents:
        path = agent.folder / f"agent-{agent.transcript.key}.jsonl"
        texts: list[str] = []
        is_run = agent.role is not None
        if _overlaps(agent.transcript, window):
            _events(path, _who(agent) if is_run else "agent", False, window, found, texts)
        if not _inside(agent.transcript.start, *window):
            continue
        if is_run:
            runs += 1
            helpers = [a for a in agents if a.under is agent and a is not agent]
            found.add("role_runs", agent.transcript.start, _run_line(agent, helpers, prices, texts))
        else:
            others += 1
    return {"sessions": len(sessions), "role_runs": runs, "others": others}


def _overlaps(transcript: costs.Transcript, window) -> bool:
    """Tells whether a transcript may hold records inside the window."""
    start, end = window
    if transcript.start is None or transcript.end is None:
        return True
    return (start is None or transcript.end > start) and (end is None or transcript.start <= end)


def pr_lines(found: Found, findings: list[dict], wait_entries: list[dict]) -> None:
    """Adds the waits and the review findings of the range's PRs.

    Args:
        found: The lines so far.
        findings: retro's review findings, each with pr, time, heading, and text.
        wait_entries: retro's waits, each with pr, wait, hours, heading, and time.
    """
    for entry in wait_entries:
        hours = entry.get("hours")
        shown = f"{hours:.2f}" if isinstance(hours, (int, float)) else "?"
        found.add("waits", costs.when(entry["time"]) if entry.get("time") else None,
                  f"PR #{entry['pr']} | {entry['wait']} | {shown} hours | "
                  f"{_plain(entry.get('heading') or '')}")
    for entry in findings:
        found.add("findings", costs.when(entry["time"]) if entry.get("time") else None,
                  f"PR #{entry['pr']} | {_plain(entry['heading'])} | {_plain(entry['text'])}")


def _key(line: Line) -> tuple:
    """The order in which lines give way to the size limit: oldest first."""
    low = datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)
    return (line.moment or low, KINDS.index(line.kind), line.order)


def _render(head: list[str], lines: list[Line], dropped: list[Line]) -> str:
    """The digest's text with some lines left out."""
    out = list(head)
    if dropped:
        counts = {kind: sum(1 for d in dropped if d.kind == kind) for kind in KINDS}
        newest = max(dropped, key=_key)
        out.append("Left out for the size limit: the " + f"{len(dropped)} oldest lines, up to "
                   f"{_clock(newest.moment)}: " + ", ".join(
                       f"{n} {NAMES[k]}" for k, n in counts.items() if n) + ".")
    gone = {id(d) for d in dropped}
    for kind in KINDS:
        kept = sorted((x for x in lines if x.kind == kind and id(x) not in gone), key=_key)
        out += ["", f"## {HEADINGS[kind]}", ""]
        out += [f"- {_clock(x.moment)} | {x.text}" for x in kept] or ["None."]
    return "\n".join(out) + "\n"


def render(head: list[str], lines: list[Line], limit: int = LIMIT) -> tuple[str, int]:
    """Writes the digest within the size limit; returns its text and the lines left out."""
    text = _render(head, lines, [])
    if len(text) <= limit:
        return text, 0
    order = sorted(lines, key=_key)
    need, total, count = len(text) - limit, 0, 0
    while count < len(order) and total < need:
        total += len(f"- {_clock(order[count].moment)} | {order[count].text}") + 1
        count += 1
    while True:
        text = _render(head, lines, order[:count])
        if len(text) <= limit or count >= len(order):
            return text, count
        count += 1


def build(repo, tag: str, window, given: list[str] | None, findings: list[dict],
          wait_entries: list[dict]) -> tuple[str, dict]:
    """Builds the digest of a version's sessions.

    Args:
        repo: The project.
        tag: The version's tag.
        window: The (start, end) commit times of the version.
        given: Transcript folders to read instead of the project's, or None.
        findings: retro's review findings with their comment times.
        wait_entries: retro's waits with their comment times.

    Returns:
        The digest's text and the report's `digest` entry, without its path.
    """
    found = Found()
    read = _sessions(repo, given, window, found, costs.load_prices())
    pr_lines(found, findings, wait_entries)
    start, end = window
    head = [f"# Sessions of {tag}", "",
            "The version's sessions from the transcripts on this PC, "
            f"{_clock(start) if start else 'the start'} to {_clock(end) if end else 'now'}, for "
            "`reflect` at the retrospective. This file stays on this PC and is never posted.", ""]
    if read["sessions"]:
        head.append(f"Read: {read['sessions']} sessions, {read['role_runs']} role runs, "
                    f"{read['others']} other agents.")
    else:
        head.append(NOT_FOUND)
    text, dropped = render(head, found.lines)
    return text, {"chars": len(text), "found": bool(read["sessions"]),
                  "sessions": read["sessions"], "role_runs": read["role_runs"],
                  "left_out": dropped,
                  "lines": {kind: sum(1 for x in found.lines if x.kind == kind) for kind in KINDS}}


def write(folder: Path, tag: str, text: str, report: str) -> None:
    """Writes the digest and retro's JSON report as `<tag>.md` and `<tag>.json` in a folder.

    The folder is `troy-mode/retro/` in the common git folder: outside the
    working tree, so neither file can be committed.
    """
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in ((f"{tag}.md", text), (f"{tag}.json", report)):
        with (folder / name).open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)

