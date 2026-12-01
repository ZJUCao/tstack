"""Follow-ups: the work a review leaves to a later PR (F07 design 6.7, R25, tstack #146).

A review, a ruling, or a security review lists that work under `Outside this
PR:` after its findings, one `- ` line each, and a `Follow-ups recorded:`
comment records older work the same way (D3). Each line is a follow-up,
`#<PR>.<n>` in posting order over the PR's comments. It stays open until a
merged PR names it on its `Follow-ups:` line, a note for a later feature takes
it over, or a `Follow-up dropped:` comment drops it with a reason. Every
follow-up lives on GitHub; the progress file's line is only a view (F07 D58).

This module is not imported by brief, so it is outside F16's instruction set.
"""

import re
from dataclasses import dataclass, field

from . import ci, github, issuedata, notes
from .errors import FlowError

BLOCK = re.compile(r"^\s*(?:\*\*)?Outside this PR:(?:\*\*)?\s*(.*?)\s*$")
ITEM = re.compile(r"^\s*[-*]\s+(\S.*?)\s*$")
_NONE = re.compile(r"^none\.?$", re.IGNORECASE)
ID = re.compile(r"#([1-9][0-9]*)\.([1-9][0-9]*)(?![0-9])")
NAMED = re.compile(r"^\s*(?:\*\*)?Follow-ups:(?:\*\*)?\s*(.*)$")
LEFT_OPEN = re.compile(r"^\s*(?:\*\*)?Follow-up left open:(?:\*\*)?\s*#([1-9][0-9]*)\.([1-9][0-9]*)"
                       r"(?![0-9])\s*[:,]?\s*(.*?)\s*$")
_TAKES = re.compile(r"^#([1-9][0-9]*)\.([1-9][0-9]*)(?![0-9.])")
# Free words that leave work to later, which retro lists outside a block (tstack #146).
DEFERRAL = re.compile(r"\b(?:later PRs?|follow[- ]?ups?|out of scope|outside this PR|"
                      r"separate PRs?|future PRs?|another PR|next PR|defer(?:s|red|ring)?)\b",
                      re.IGNORECASE)
# A list may hold only a PR's first 100 comments; such a PR is read again.
LIST_COMMENTS = 100
OPEN, CLOSED, DROPPED, TAKEN = "open", "closed", "dropped", "taken"


@dataclass
class FollowUp:
    """One follow-up.

    Attributes:
        id: `#<PR>.<n>`.
        pr: The PR whose comment holds it.
        place: Its place among the PR's follow-ups, from 1.
        text: The line without its bullet.
        heading: The first line of its comment.
        url: Its comment's URL, or None.
        created: Its comment's createdAt, or None.
        state: open, closed, dropped, or taken.
        when: When it ended, or None.
        by: The merged PR that closed it.
        reason: Why it was dropped.
        end_url: The drop comment's or the note's URL.
        feature: The feature whose note took it over.
    """

    id: str
    pr: int
    place: int
    text: str
    heading: str
    url: str | None
    created: str | None
    state: str = OPEN
    when: str | None = None
    by: int | None = None
    reason: str | None = None
    end_url: str | None = None
    feature: str | None = None

    def entry(self) -> dict:
        """The keys every list of follow-ups gives."""
        return {"id": self.id, "pr": self.pr, "url": self.url, "heading": self.heading,
                "text": self.text, "created": self.created}


@dataclass
class Ledger:
    """Every follow-up the engine read, or why it could not read them.

    Attributes:
        items: The follow-ups, by PR and place.
        prs: Every PR read, with its description and comments.
        error: Why the follow-ups are not known, else None.
    """

    items: list[FollowUp] = field(default_factory=list)
    prs: list[dict] = field(default_factory=list)
    error: str | None = None

    def find(self, fid: str) -> FollowUp | None:
        """The follow-up with this ID, or None."""
        return next((item for item in self.items if item.id == fid), None)


# --------------------------------------------------------------------------- reading text


def _rest(body: str) -> list[str]:
    """A comment's lines after its heading."""
    return (body or "").replace("\r\n", "\n").split("\n")[1:]


def is_review(first: str) -> bool:
    """Tells whether a heading is a review, a ruling, or a security review."""
    return bool(github.REVIEW.match(first) or github.RULING.match(first)
                or github.SECURITY.match(first))


def split(lines: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Splits a review comment's lines at its block.

    Returns:
        The lines before the block, the block's follow-ups, and the lines after
        the block's end. Without a block, all lines come first.
    """
    for index, line in enumerate(lines):
        found = BLOCK.match(line)
        if not found:
            continue
        items = [found.group(1)] if found.group(1) and not _NONE.match(found.group(1)) else []
        end = index + 1
        while end < len(lines):
            if lines[end].strip():
                item = ITEM.match(lines[end])
                if not item:
                    break
                items.append(item.group(1))
            end += 1
        return lines[:index], items, lines[end:]
    return lines, [], []


def recorded(body: str) -> list[str]:
    """The follow-ups one troy-mode comment on a PR records, in order."""
    first = github.heading(body)
    if github.RECORDED.match(first):
        return [m.group(1) for m in map(ITEM.match, _rest(body)) if m]
    if not is_review(first):
        return []
    return split(_rest(body))[1]


def findings_part(body: str) -> list[str]:
    """A review comment's lines after its heading, up to its block (retro's findings)."""
    return split(_rest(body))[0]


def named(body: str | None) -> list[str]:
    """The IDs a PR description's `Follow-ups:` lines name, each once, in order."""
    found: list[str] = []
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        match = NAMED.match(line)
        if match:
            found += [f"#{m.group(1)}.{m.group(2)}" for m in ID.finditer(match.group(1))]
    return list(dict.fromkeys(found))


def left_open(body: str | None) -> dict[str, str]:
    """The `Follow-up left open: <ID>: <why>` lines of a release PR's description, by ID.

    A line without a reason does not count.
    """
    found: dict[str, str] = {}
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        match = LEFT_OPEN.match(line)
        if match and match.group(3):
            found.setdefault(f"#{match.group(1)}.{match.group(2)}", match.group(3))
    return found


def dropped(body: str) -> tuple[list[str], str | None]:
    """The IDs a `Follow-up dropped:` comment drops, and its reason; ([], None) for others."""
    match = github.DROPPED.match(github.heading(body))
    if not match:
        return [], None
    ids = [f"#{m.group(1)}.{m.group(2)}" for m in ID.finditer(match.group(1))]
    reason = next((line.strip() for line in _rest(body) if line.strip()), None)
    return ids, reason


def taken_id(source: str) -> str | None:
    """The follow-up a note's source names first, such as `#105.1, ...`, or None."""
    match = _TAKES.match((source or "").strip())
    return f"#{match.group(1)}.{match.group(2)}" if match else None


def deferrals(body: str) -> list[str]:
    """The lines of a review comment outside its block that defer work in free words."""
    if not is_review(github.heading(body)):
        return []
    before, _, after = split(_rest(body))
    return [line.strip() for line in before + after if DEFERRAL.search(line)]


# --------------------------------------------------------------------------- the ledger


def _number(pr: dict) -> int:
    """A PR's number, 0 when gh gave none."""
    try:
        return int(pr.get("number", 0))
    except (TypeError, ValueError):
        return 0


def comments_of(pr: dict) -> list[dict]:
    """A listed PR's comments, oldest first (createdAt), each with body, createdAt, and url."""
    items = [c for c in pr.get("comments") or [] if isinstance(c, dict)]
    return sorted(items, key=lambda c: str(c.get("createdAt") or ""))


def _older(moment: str | None, than: str | None) -> bool:
    """Tells whether one of gh's times is before another; False when either is missing."""
    first, second = ci.when(moment) if moment else None, ci.when(than) if than else None
    return first is not None and second is not None and first < second


def collect(prs: list[dict], found_notes: list) -> list[FollowUp]:
    """Every follow-up of the PRs, with how each ended (F07 design 6.7).

    Args:
        prs: Every PR, open, merged, and closed, as `gh pr list` gives them,
            with state, mergedAt, body, and comments.
        found_notes: The notes for later features on the progress issues.
    """
    items: list[FollowUp] = []
    events: list[tuple[str, str, str, dict]] = []
    for pr in sorted(prs, key=_number):
        number, place = _number(pr), 0
        for comment in comments_of(pr):
            body = str(comment.get("body") or "")
            for text in recorded(body):
                place += 1
                items.append(FollowUp(f"#{number}.{place}", number, place, text,
                                      github.heading(body), comment.get("url") or None,
                                      comment.get("createdAt") or None))
            ids, reason = dropped(body)
            events += [(str(comment.get("createdAt") or ""), DROPPED, fid,
                        {"reason": reason, "end_url": comment.get("url") or None})
                       for fid in ids]
        if str(pr.get("state") or "").upper() == "MERGED":
            events += [(str(pr.get("mergedAt") or ""), CLOSED, fid, {"by": number})
                       for fid in named(pr.get("body"))]
    for note in found_notes:
        fid = taken_id(note.source)
        if fid:
            events.append((note.created or "", TAKEN, fid,
                           {"feature": note.target, "end_url": note.url or None}))
    by_id = {item.id: item for item in items}
    for moment, kind, fid, values in sorted(events, key=lambda e: e[0]):
        item = by_id.get(fid)
        if item is None or item.state != OPEN or _older(moment, item.created):
            continue
        item.state, item.when = kind, moment or None
        for key, value in values.items():
            setattr(item, key, value)
    return items


def _complete(repo, prs: list[dict]) -> None:
    """Reads again each PR whose list entry may hold only its first 100 comments."""
    for pr in prs:
        if len(pr.get("comments") or []) >= LIST_COMMENTS:
            pr["comments"] = [{"body": i["body"], "createdAt": i["time"], "url": i["url"]}
                              for i in github.comment_items(repo, _number(pr))]


def note_list(issues) -> list:
    """Every note for a later feature on the progress issues read, oldest first."""
    if issues is None or not issues.readable:
        return []
    return notes.collect((i.number, i.body, i.comment_items) for i in issues.items)


def read(repo, issues, prs: list[dict] | None) -> Ledger:
    """The ledger from the issues and the PR list already read (status, note).

    Args:
        repo: The checkout.
        issues: The issues read, or None when they were not.
        prs: Every PR read with them, or None.

    Returns:
        The ledger; its error says why the follow-ups are not known. With
        issues turned off, the PRs are read here, and no note takes one over.
    """
    if issues is None:
        return Ledger(error="the issues and PRs were not read")
    if issues.skipped:
        try:
            prs = issuedata.read_prs(repo)
        except FlowError as exc:
            return Ledger(error=str(exc))
    elif issues.error:
        return Ledger(error=issues.error)
    prs = list(prs or [])
    try:
        _complete(repo, prs)
    except FlowError as exc:
        return Ledger(error=str(exc))
    return Ledger(collect(prs, note_list(issues)), prs)


def load(state) -> None:
    """Reads the follow-ups into state.follow_ups once status has read the issues."""
    if state.repo is None or not state.origin:
        state.follow_ups = None
        return
    state.follow_ups = read(state.repo, state.issues, state.all_prs)


# --------------------------------------------------------------------------- views


def _open_prs(ledger: Ledger) -> list[dict]:
    """The open PRs of the list, by number."""
    return sorted((pr for pr in ledger.prs if str(pr.get("state") or "").upper() == "OPEN"),
                  key=_number)


def status_part(state, messages: list[str]) -> dict | None:
    """status's `follow_ups`: the open ones, the unmatched names, and the error.

    Args:
        state: The project's state, after load.
        messages: The report's notes; a line is added for each unmatched name
            and for an error.
    """
    ledger: Ledger | None = getattr(state, "follow_ups", None)
    if ledger is None:
        return None
    if ledger.error:
        messages.append(f"The follow-ups could not be read ({ledger.error}); none is listed, "
                        "and the release step cannot check them.")
        return {"open": [], "unmatched": [], "error": ledger.error}
    naming = [(_number(pr), named(pr.get("body"))) for pr in _open_prs(ledger)]
    opened = []
    for item in ledger.items:
        if item.state == OPEN:
            opened.append({**item.entry(),
                           "named_by": [n for n, ids in naming if item.id in ids]})
    unmatched = []
    for number, ids in naming:
        for fid in ids:
            item = ledger.find(fid)
            if item is not None and item.state == OPEN:
                continue
            why = "unknown" if item is None else item.state
            unmatched.append({"pr": number, "id": fid, "why": why})
            messages.append(f"PR #{number}'s Follow-ups line names {fid}, which is no open "
                            f"follow-up ({why}): fix the line before the merge.")
    return {"open": opened, "unmatched": unmatched, "error": None}


def progress_text(state) -> str:
    """The progress file's Follow-ups value: `<n> open` with the IDs, or `not read`."""
    ledger: Ledger | None = getattr(state, "follow_ups", None)
    if ledger is None or ledger.error:
        return "not read"
    ids = [item.id for item in ledger.items if item.state == OPEN]
    return f"{len(ids)} open" + (f" ({', '.join(ids)})" if ids else "")


def release_part(state, pr: dict | None) -> tuple[list[str], list[dict]]:
    """The open follow-ups still to resolve before the release test, and those left open.

    Args:
        state: The project's state, after load.
        pr: The open release PR, or None.

    Returns:
        (IDs to resolve, [{"id", "why"}] left open on the release PR's
        description). Both empty when the follow-ups are not known.
    """
    ledger: Ledger | None = getattr(state, "follow_ups", None)
    if ledger is None or ledger.error:
        return [], []
    number = _number(pr) if pr else None
    body = next((p.get("body") for p in ledger.prs if _number(p) == number), None)
    left = left_open(body) if number is not None else {}
    ids = [item.id for item in ledger.items if item.state == OPEN]
    return ([fid for fid in ids if fid not in left],
            [{"id": fid, "why": left[fid]} for fid in ids if fid in left])


def retro_part(items: list[FollowUp], since, until) -> dict:
    """retro's `follow_ups` for a version's time (F07 design 6.7).

    Args:
        items: Every follow-up, from collect.
        since: The previous version's release commit time, or None.
        until: This tag's release commit time, or None.
    """
    def inside(moment: str | None) -> bool:
        found = ci.when(moment) if moment else None
        if found is None:
            return True
        return (since is None or found > since) and (until is None or found <= until)

    def recorded_by_end(item: FollowUp) -> bool:
        found = ci.when(item.created) if item.created else None
        return found is None or until is None or found <= until

    def still_open(item: FollowUp) -> bool:
        if item.state == OPEN:
            return True
        ended = ci.when(item.when) if item.when else None
        return until is not None and ended is not None and ended > until

    part = {"opened": [i.entry() for i in items if inside(i.created)]}
    ended = [i for i in items if i.state != OPEN and inside(i.when)]
    part["closed"] = [{**i.entry(), "by": i.by} for i in ended if i.state == CLOSED]
    part["dropped"] = [{**i.entry(), "reason": i.reason, "end_url": i.end_url}
                       for i in ended if i.state == DROPPED]
    part["taken"] = [{**i.entry(), "feature": i.feature, "end_url": i.end_url}
                     for i in ended if i.state == TAKEN]
    part["open"] = [i.entry() for i in items if recorded_by_end(i) and still_open(i)]
    return part
