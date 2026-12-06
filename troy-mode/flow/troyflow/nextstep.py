"""The next action, decided from the state (F07 design sections 4, 8, 10, and 11, F08 3.3,
F09 3.2, F15 5.2).

The first rule that holds wins. The skill holds the judgment about what to do
with it; this module only reads the exact rules.
"""

import re

from troycheck.frontmatter import version_key

from . import bugplan, releases, rulestate, spot
from . import repo as git
from .nextentry import STILL_FAILS, attempt_flags, make
from .repo import MAIN
from .requirements import FEATURE_ID
from .requirements import approved, doc_version
from .rework import change_index
from .stages import AUTHOR_TASK, KIND_TASK, branch, feature_stage, parse_subject, plain, title
from .state import ARCHITECTURE, REQUIREMENTS, SETUP_TITLE, State, is_approved, next_feature, \
    pr_entry

ASK_TITLE = spot.ASK_TITLE
RECORD_REQUIREMENTS = f"[docs] Record Troy's approval of {REQUIREMENTS}"
_next = make
PLAN_TITLE = re.compile(r"\[docs\] (?:Add|Update) the (v\d+\.\d+) test plan")


def _record(doc: str, slug: str, **values) -> dict:
    """The next entry for a [docs] PR that records Troy's approval of a document."""
    return _next("record-approval", doc=doc, title=f"[docs] Record Troy's approval of {doc}",
                 branch=f"troy-mode/approve-{slug}", merged_by="f07", **values)


def _is_release(pr: dict) -> bool:
    """Tells whether an open PR is a release PR, "[docs] Release vX.Y.Z" (F08 design 5.4)."""
    return releases.release_tag(plain(str(pr.get("title") or ""))) is not None


def _pr_order(pr: dict) -> tuple[int, int]:
    """Sorts open PRs: bugs' plan PRs, side PRs, feature stage PRs, then release PRs, by number.

    A bug's plan PR comes before its PR A (R30), a side PR before the stage PR it
    interrupts (F07 design 5.1, 8.7), and a release PR waits for every other PR,
    such as a bug's (F08 design 3.3).
    """
    title = str(pr.get("title") or "")
    if bugplan.bug_of(title):
        group = 0
    elif _is_release(pr):
        group = 3
    else:
        group = 2 if feature_stage(title) is not None else 1
    return (group, int(pr.get("number", 0)))


def title_task(title: str) -> tuple[str | None, str | None]:
    """The author task and the item of an open PR, from its title alone.

    Returns:
        (task, item). The task is None for a PR whose author the title does not
        give, such as a [docs] PR or a test fix.
    """
    parsed = parse_subject(title)
    kind = parsed.kind if parsed else None
    item = parsed.id if parsed else None
    found = feature_stage(title)
    task = AUTHOR_TASK.get(found[1]) if found else KIND_TASK.get(kind or "")
    plan = PLAN_TITLE.fullmatch(plain(title))
    if plan:
        task, item = "TM7", plan.group(1)
    elif kind == "version-tests":
        task = "TE3" if parsed.summary.startswith("Fix ") else "TE5"
    rule = rulestate.pr_rule(title)
    if rule:
        item, task = rule
    planned = bugplan.bug_of(title)
    if planned:
        task, item = "AR4", planned
    return task, item


def _pr_next(state: State, pr: dict) -> dict:
    """The next entry for continuing an open PR, with its ruling and attempt flags (F18)."""
    entry = pr_entry(state, pr)
    task, item = title_task(entry["title"] or "")
    found = _next("continue-pr", pr=entry["number"], title=entry["title"],
                  branch=entry["branch"], item=item, stage=entry["stage"], task=task,
                  merged_by=entry["merged_by"], rounds=entry["rounds"],
                  attempts=entry["attempts"])
    notes = pr["notes"]
    _ruled(found, notes)
    return attempt_flags(found, notes.escalated_since_attempt)


def _ruled(entry: dict, notes) -> None:
    """Gives a PR whose review loop's round 3 requested changes its ruling step (F18 5.2).

    No ruling yet: the ruler rules (`ruling`). A `fix` ruling: the author runs
    once more (`ruled-revision`), then the ruler checks. `not fixed`: the
    author's work still fails, so it escalates (W7) until an escalation is
    recorded. `merge` and `fixed` let the stage go on to its merge.
    """
    ruling = notes.ruling
    if ruling is None:
        return
    entry["ruling"] = dict(ruling)
    if ruling["result"] is None:
        entry.update(action="ruling", task=ruling["task"])
    elif ruling["result"] == "fix":
        entry["action"] = "ruled-revision"
    elif ruling["result"] == "not fixed" and not notes.escalated_since_ruling:
        entry["escalate"] = STILL_FAILS


def _stale_rework(state: State, pr: dict) -> dict | None:
    """The rework entry for a stage PR opened before a requirement change, or None.

    The PR's feature is in rework, and its branch on origin is missing or does
    not hold the newest change commit, so AR4 must name the stage to redo
    before the PR goes on (design 11.2).
    """
    found = feature_stage(str(pr.get("title") or ""))
    if not found or not state.in_rework(found[0]):
        return None
    head = str(pr.get("headRefName") or "")
    ref = f"refs/remotes/origin/{head}"
    change = state.change_commit()
    if head and change and git.commit_of(state.repo, ref) and git.is_ancestor(state.repo, change,
                                                                             ref):
        return None
    return _next("rework", item=found[0], stage=state.current(found[0]), task="AR4",
                 pr=int(pr.get("number", 0)), title=pr.get("title"), branch=pr.get("headRefName"))


def _setup_next(state: State) -> dict | None:
    """The next entry for the requirements, the architecture, and the pack, or None."""
    if state.docs.get(REQUIREMENTS) is None:
        return _next("requirements", title="[docs] Add the requirements", doc=REQUIREMENTS,
                     branch="troy-mode/requirements", merged_by="troy")
    if not is_approved(state, REQUIREMENTS):
        return _record(REQUIREMENTS, "requirements")
    if state.docs.get(ARCHITECTURE) is None:
        return _next("architecture", title="[docs] Add the architecture", doc=ARCHITECTURE,
                     branch="troy-mode/architecture", merged_by="troy")
    if not is_approved(state, ARCHITECTURE):
        return _record(ARCHITECTURE, "architecture")
    if not state.lang:
        return _next("language", merged_by="f07")
    return None


def _spot_off(state: State) -> dict | None:
    """The [rules] PR that turns spot checks off after an overturn (F18 design 7.4), or None."""
    if state.spot_off is None:
        return None
    return _next("spot-off", title=ASK_TITLE, branch=spot.OFF_BRANCH, merged_by="f07",
                 overturn={"issue": state.spot_off["issue"],
                           "ruling": state.spot_off["overturn"]})


def _change_record(state: State) -> dict | None:
    """The record entry for a requirement change that Troy merged on GitHub, or None.

    Approving in chat raises the requirements to a new major version inside the
    change commit; a merge on GitHub leaves a minor part (design 11.2).
    """
    index = change_index(state.subjects)
    if index is None:
        return None
    version = doc_version(git.read(state.repo, state.log[index][0], REQUIREMENTS))
    key = version_key(version) if version else None
    if key is None or len(key) < 2 or key[1] == 0:
        return None
    if any(plain(s) == RECORD_REQUIREMENTS for s in state.subjects[:index]):
        return None
    return _record(REQUIREMENTS, "requirements")


def _merged_index(subjects: list[str], fid: str, stage: int) -> int | None:
    """The place of a feature stage's newest merge in origin/main's subjects, newest first."""
    return next((i for i, s in enumerate(subjects) if feature_stage(s) == (fid, stage)), None)


def _approval_records(state: State) -> dict | None:
    """The next entry for a PR 1 or PR 2 that Troy merged on GitHub (design 8.6), or None.

    Only a merge after the newest [rules] Set the features Troy approves can
    need a record: that PR changes which features Troy approves, and the PRs
    that merged before it under the old count were F07's, as spot checks'
    samples are (F18 design 7.1 and 7.4). An accepted feature needs none.
    """
    count_set = next((i for i, s in enumerate(state.subjects) if plain(s).startswith(ASK_TITLE)),
                     None)
    for stage, name in ((1, "design"), (2, "test-plan")):
        for fid in state.order or []:
            merged = state.merged.get(fid, set())
            if not state.troy_approves(fid) or stage not in merged or 6 in merged:
                continue
            place = _merged_index(state.subjects, fid, stage)
            if count_set is not None and place is not None and place > count_set:
                continue
            folder = state.feature_folder(fid)
            doc = f"{folder}/{name}.md" if folder else None
            if doc and not approved(doc_version(git.read(state.repo, MAIN, doc))):
                return _record(doc, f"{fid.lower()}-{name}", item=fid, stage=stage)
    return None


def _bug_next(state: State) -> dict | None:
    """The next entry for a bug's next PR (design 11.1), or None.

    PR B follows a merged PR A; PR A follows a merged plan PR (R30), with the
    summary of the bug's open issue. Bugs are taken by number.
    """
    known = {bug["id"]: bug for bug in state.bugs}
    planned = bugplan.merged(state.subjects)
    for bid in sorted(set(known) | planned, key=lambda b: int(b[1:])):
        bug = known.get(bid, {"test_merged": False, "fixed": False})
        if bug["fixed"]:
            continue
        if bug["test_merged"]:
            return _next("bug", item=bid, task="DV3", title=f"[{bid} B/B fix] {bug['summary']}",
                         branch=f"troy-mode/{bid.lower()}-fix", merged_by="f07")
        if bid in planned:
            return _next("bug", item=bid, task="TE2", title=_pr_a_title(state, bid),
                         branch=f"troy-mode/{bid.lower()}-test", merged_by="f07")
    return None


def _pr_a_title(state: State, bid: str) -> str | None:
    """PR A's title from the bug's open issue, or None when it is not open (R30)."""
    issue = next((i for i in releases.open_bug_issues(state) if i["number"] == int(bid[1:])),
                 None)
    return f"[{bid} A/B test] {issue['title']}" if issue else None


def _rework_next(state: State) -> dict | None:
    """The next entry for the next feature when a requirement change sent it back, or None."""
    fid = next_feature(state)
    if fid is None or not state.merged.get(fid) or not state.in_rework(fid):
        return None
    return _next("rework", item=fid, stage=state.current(fid), task="AR4")


def _ask_due(state: State) -> bool:
    """Tells whether F07 must ask Troy about approving later features (design 8.6, D62)."""
    count, order = state.approves_first, state.order or []
    if count <= 0 or len(order) <= count:
        return False
    last = order[count - 1]
    accept = next((i for i, s in enumerate(state.subjects)
                   if feature_stage(s) == (last, 6)), None)
    if accept is None:
        return False
    return not any(s.startswith(ASK_TITLE) for s in state.subjects[:accept])


def _stage_next(state: State, attempts: int) -> dict:
    """The next entry for the next feature's next stage, or all-accepted."""
    fid = next_feature(state)
    feature = state.feature(fid)
    if fid is None or feature is None:
        return _next("all-accepted")
    stage = state.current(fid)
    stage_title = title(fid, stage, feature.name)
    return _next("stage", item=fid, stage=stage, task=AUTHOR_TASK[stage], title=stage_title,
                 branch=branch(fid, stage), merged_by=state.merged_by(stage_title),
                 attempts=attempts)


def _open_pr_next(state: State, current: list[dict], notes: list[str],
                  attempts: int) -> dict:
    """The next entry when troy-mode PRs are open: the first one in order goes on."""
    if len(current) > 1:
        notes.append(f"{len(current)} troy-mode PRs are open; PR #{current[0]['number']} "
                     "comes first. troy-mode works on one PR at a time.")
    stale = _stale_rework(state, current[0])
    if stale:
        return stale
    entry = _pr_next(state, current[0])
    entry["attempts"] = max(entry["attempts"], attempts)
    return entry


# The actions before which Troy's new ideas are taken in: the next new thing
# (F15 design 5.2). A stage counts only as a feature's first, and a release only
# before its release PR opens.
_IDEAS_BEFORE = ("ask-approvals", "version-test-plan", "all-accepted")


def _ideas_due(state: State, entry: dict) -> bool:
    """Tells whether new ideas come before this entry: a natural stop (F15 D143)."""
    action = entry["action"]
    return (action in _IDEAS_BEFORE or (action == "release" and entry.get("pr") is None)
            or (action == "stage" and entry.get("stage") == 1))


def _with_issues(state: State, entry: dict) -> dict:
    """Adds the progress issue or checklist to an entry, or gives the ideas action first."""
    from . import issuedata, issuesync  # noqa: PLC0415  (only with issues read)

    issues = state.issues
    if not isinstance(issues, issuedata.Issues) or not issues.readable:
        return entry
    new = [i.number for i in issues.ideas() if issuedata.is_new(i)]
    if new and _ideas_due(state, entry):
        return _next("ideas", task="PM6", ideas=new)
    if entry["action"] in ("stage", "continue-pr") and FEATURE_ID.fullmatch(entry["item"] or ""):
        entry["issue"] = issuesync.progress_number(state, entry["item"])
    elif entry["action"] == "release":
        found = issuesync.open_checklist(state, issues)
        entry["issue"] = found.number if found else None
    return entry


def decide(state: State, attempts: int = 0) -> tuple[dict, list[str]]:
    """Decides the next action, then adds what F15's issues say (F15 design 3.3)."""
    entry, notes = _decide(state, attempts)
    return _with_issues(state, entry), notes


def _decide(state: State, attempts: int = 0) -> tuple[dict, list[str]]:
    """Decides the next action.

    Args:
        state: The project's state.
        attempts: Attempts counted in the carried notes, for the next stage.

    Returns:
        The next entry and notes about the choice.
    """
    notes: list[str] = []
    current = sorted((pr for pr in state.prs if parse_subject(str(pr.get("title") or ""))),
                     key=_pr_order)
    setup_open = any(pr.get("title") == SETUP_TITLE for pr in current)
    if state.repo is None or not state.origin or (not state.installed and not setup_open):
        return _next("setup", title=SETUP_TITLE, branch="troy-mode/init", merged_by="f07"), notes
    release_first = bool(current) and _is_release(current[0])
    if current and not release_first:
        return _open_pr_next(state, current, notes, attempts), notes
    found = _setup_next(state)
    if found:
        return found, notes
    if state.order_problems:
        return _next("order-problem"), notes
    for rule in (_change_record, _approval_records, _spot_off, releases.record_rule,
                 releases.tag_rule, _bug_next, _rework_next):
        found = rule(state)
        if found:
            return found, notes
    found = (releases.retro_rule(state, notes)
             or releases.release_rule(state, release_first)
             or rulestate.cleanup_rule(state.rules))
    if found:
        return found, notes
    if _ask_due(state):
        return _next("ask-approvals", title=ASK_TITLE, branch="troy-mode/approvals",
                     merged_by="f07"), notes
    found = releases.plan_rule(state, next_feature(state))
    if found:
        return found, notes
    return _stage_next(state, attempts), notes
