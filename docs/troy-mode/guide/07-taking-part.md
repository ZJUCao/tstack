# 7. Where you take part

| | |
| --- | --- |
| Version | 0.5 |
| Date | 2026-12-08 |
| Source of truth | This English file. [`07-taking-part.zh-CN.md`](07-taking-part.zh-CN.md) is the Chinese mirror. |

troy-mode is built so that you appear only for decisions. This page lists the steps that wait for you, what troy-mode does alone, what the status labels mean, and how to pick up work in a new session.

## 7.1 The steps that wait for you

Only these steps wait for your approval ([requirements section 3.3](../requirements.md#33-where-troy-takes-part)):

1. Each project's requirements, and each requirement change.
2. Each project's architecture.
3. PR 1 (the design) and PR 2 (the test plan) of the first features, 3 by default, and with spot checks on, a later one marked risky ([section 3.4](03-features.md#34-after-the-first-features)).
4. Each version, by testing it on your own devices ([section 5.4](05-release.md#54-your-test-on-your-devices)).
5. Every escalation (section 7.3).

For steps 1 to 3, the PR's description opens with a one-page summary for you, first in Chinese, then in English ([F14 design](../design/F14-summary.md)): what changes for you as a user, each point you decide, numbered, with its options and a recommendation, and the risks. troy-mode also sends you the summary in chat, in the language you write in, with the PR's link. The comment `Waiting for Troy: approve this PR` only points to it. Every design, test plan, requirements, and architecture PR opens with such a summary, even one that troy-mode merges itself, and CI checks it (R22).

You approve steps 1 to 3 in chat or by merging the PR on GitHub:

- **In chat**, reply that you approve. "全按推荐", "all as recommended", or "approved" takes every recommendation of the summary. To pick another option, give its number and the option, for example "2: option 2": troy-mode treats that as a request for changes. troy-mode records "Approved by Troy" with the date in the document's header and change log, in both languages, and merges the PR ([F08 design D77](../design/F08-release.md#13-decisions-for-troy)).
- **On GitHub**, merge the PR. troy-mode then records the approval in a `[docs] Record Troy's approval of <document>` PR, which it merges ([F07 design D61](../design/F07-entry-skill.md#16-decisions-for-troy)).
- **To ask for changes**, say what to change, in chat or as a comment on the PR. The author revises, as a review round, and the PR waits for you again.

Two more answers of yours start or stop work: a rule proposal ([section 6.1](06-rules.md#61-add-a-rule-for-this-project)), and the question after the first features. A step that waits for you is written in the progress file as "Waiting on Troy", so any session knows it.

The Product Manager's instructions keep these steps and the escalations of section 7.3 as the waits W1 to W11 ([F18 design section 4](../design/F18-fewer-stops.md)). Each wait carries its ID: a `Wait: W<n>` line under the comment's heading, and the same ID in the progress file and on the feature's progress issue. troy-mode stops nowhere else: a question that no step asks it decides itself, and says what it chose and why in the PR and its report. The retrospective lists any stop without an ID.

**Overturning a ruling.** When a review loop still disagrees after round 3, the Architect, or the Product Manager on the Architect's own review, rules on each finding and writes the reason in the PR; troy-mode tells you in its report, and the feature's progress issue shows a line for it. Until the feature's acceptance, you overturn a ruling with a comment on that progress issue, or in chat, saying which side wins. troy-mode answers there with `Overturn: <link to the ruling>`, holds the feature, carries your decision out through the usual PRs, a design update, a test fix, or a bug fix, and posts `Overturn carried out:` when they have merged ([F18 design section 5](../design/F18-fewer-stops.md)).

**Spot checks.** With spot checks on, troy-mode merges a sampled design or test plan without you, posts `Spot check for Troy: review after the merge` on it, and sends you its summary under "Spot checks, after the merge". To disagree, comment on the feature's progress issue as for a ruling; after the feature's acceptance, open an idea that names the PR. Either is an overturn of the sample, and it turns spot checks off at once ([F18 design section 7](../design/F18-fewer-stops.md)).

## 7.2 What troy-mode does alone

troy-mode merges every PR except those that wait for you, once every review approved and every check passed (R18). Its other rights ([F07 design section 9](../design/F07-entry-skill.md#9-escalation-57)):

- push its own branches, with `--force-with-lease`;
- open, edit, comment on, close, and merge its own PRs, within R18;
- open `bug` issues in the project;
- create the labels `idea`, `progress`, and `device-test` when they are missing, and keep its progress issues and device-test checklists; comment on, label, and close your ideas, and open an idea issue for an idea you give in chat that waits ([section 7.6](#76-from-your-phone));
- delete its own branches after their PR merges;
- after you accept a version, create its GitHub release on the release PR's merge commit;
- merge the PRs of a rule you approved.

Anything else asks you first. In particular, nothing outside the project happens without your yes: creating the GitHub repository at setup, and opening an issue in tstack for a rule for every project. troy-mode never commits on `main`, pushes `main`, or opens a PR from `main` (R21), never deletes an issue or a label, never ticks a box of your checklist, and never works around a refused permission.

## 7.3 Answer an escalation

troy-mode stops and asks you when ([requirements section 5.7](../requirements.md#57-escalation)):

- a change needs the requirements or the architecture to change;
- an author's work still fails its checks after 3 attempts and one more that tests what they assumed, or after a ruling it was given;
- a new third-party dependency is needed;
- a role moved `HEAD` or the branch, or wrote outside its scope twice, or CI failed twice outside the authors' files;
- a permission or auto mode refuses a step troy-mode needs, which it never works around;
- an action is irreversible and outside its rights, such as a force push or deleting data.

The message, in your language, says where it stopped, why, the facts with links, the options, and a recommendation, in the shape of requirements Prototype C. It is also posted in English on the open PR as `Escalation: <trigger>`, or on the bug's issue when no PR is open yet. This one is from the trial's issue [#13](https://github.com/ZJUCao/troy-mode-trial/issues/13), shortened:

```text
Escalation: a new third-party dependency is needed

Stopped at: B13, PR B (fix), before any code change.
Why: Troy asked for the fix to use pathvalidate, a new third-party runtime dependency (R16);
it also needs a requirement change.
Option A: no dependency. count_words raises FileNotFoundError when os.fspath(path) is "",
as open("") does. No document changes; PR B can go on at once.
Option B: add pathvalidate. Needs a requirement change, a dependency table and ADR in the
architecture, and still the wrapper.
Recommendation: A, because it fixes the bug in about two lines.
```

Your answer must contain your decision: one of the options, such as "A", or a decision of your own, with anything the roles need to know to follow it. For a new dependency, accept or refuse it. troy-mode puts your decision into the next role's brief and goes on, in this session or a new one.

## 7.4 Status labels

A feature's status in the requirements' features table says how far it really goes (R13, [F01 design section 7](../design/F01-templates.md#7-feature-status-labels)):

| Label | Set when |
| --- | --- |
| Not started | The requirements are approved. |
| Passes tests on main | PR 6 merges. The feature's tests are now must-pass. It has not been checked on your devices. |
| Ran for real on Troy's PC | PR 6 merges with a real run in which the feature's own prototype commands ran on your PC and matched, apart from those that wait for a later feature (F12). It has not been checked in Windows Terminal itself or on your devices. |
| Usable on Troy's devices | You accept the version that contains it, after running every scenario of yours on your devices, or a later device test runs those you did not run (R29). |
| Needs rework (...) | An approved requirement change affects it before it is accepted. The brackets name the change. |

So "Passes tests on main" means the code and its tests are merged and pass in CI. "Ran for real on Troy's PC" also means that troy-mode ran the commands you type on your PC, and their output matched the prototypes. "Usable on Troy's devices" means you tested the whole version on your own devices and accepted it; after an acceptance without some scenarios, it waits for a later device test that runs them (R29). The stage in between lives in the progress file.

## 7.5 Continue in a new session

troy-mode keeps no state in the conversation. The state is in git and on GitHub: commit subjects on `origin/main`, open PRs, and troy-mode's own comments on them. The progress file, `.troy-mode/progress.md`, is a local view of that state, rebuilt from it when it is missing or old ([F07 design section 5](../design/F07-entry-skill.md#5-state-d58)). So a session can stop at any point, even in the middle of a feature.

To pick up, open a new session in the project and type:

```text
/tstack:troy-mode continue
```

"status", or the command with no request, does the same. troy-mode reports where the project stands and what waits on you, then goes on with the next step as far as the request reaches. In the F09 trial, a new session found a rule's cleanup this way and merged it:

```text
P01's cleanup is done: PR #32 is merged, and P01 has no baseline lines left.
Next: F02 "Count lines", stage 2, the test plan PR [F02 2/6 test-plan] Count lines.
F02 is one of the first 3 features you approve, so this PR will wait for your approval.
This run did only the cleanup. To go on with F02, say "continue".
```

That excerpt is translated from Chinese, the language that session ran in. Only the progress file's notes and the attempts counted before a PR existed are lost when the file is lost. A note also lasts only while its feature and stage stay the same, so a note for a later feature, such as a reviewer's point for F12's design written during F03, is dropped when the stage moves on. In the pilot, the session kept such notes in its own memory for the project folder, which a session on another PC does not have ([issue #67](https://github.com/ZJUCao/troy-pstack/issues/67)).

**After a usage limit.** When your plan's 5-hour limit stops the session in the middle of a step, wait for the reset and reply in the same session, for example with "continue". In the pilot this happened five times in six days, once in the middle of an Interface Designer run, and the session went on each time. A long session also fills its context: Claude Code then compacts the conversation, 15 times in the pilot's one session, and troy-mode goes on from the state in git and on GitHub.

## 7.6 From your phone

Since F15, you can follow and steer a project from the GitHub app, through issues in the project's repository ([F15 design](../design/F15-issues.md)). Documents stay in the repository; an issue only shows the state or carries your input. Nothing runs while you are away: troy-mode reads your edits and comments at its next run on your PC, such as `/tstack:troy-mode continue`.

| On the phone, you | troy-mode, at its next run |
| --- | --- |
| Open an issue from the template "Idea / 想法", or any issue with no label | Takes the idea in at the next natural stop ([section 4.2](04-bugs-and-changes.md#42-change-a-requirement)) and comments what it is, in your language |
| Comment on an idea | Reads it with the idea: more detail, or your answer to its question |
| Comment on a feature's progress issue | Reads it as a message in chat: a question gets a `Reply to Troy` comment, a remark about the open PR goes to that PR's author |
| Comment on a PR that waits for you, or leave a "Comment" review | Takes it as your reply in chat: "全按推荐", "all as recommended", or "approved" approves the PR; another option asks for changes |
| Tick boxes of a device-test checklist, or comment on it | Takes every box ticked as your acceptance of the version ([section 5.4](05-release.md#54-your-test-on-your-devices)) |
| Edit troy-mode's text, or close a progress issue or a checklist | Puts its text back, or reopens it |

The labels are `idea`, `progress`, and `device-test`. troy-mode creates the ones that are missing and never changes one that exists. Its issues are in Chinese first, with the English folded below, and hold no document text beyond your scenarios: they link to the documents on `main`.

GitHub never notifies you about your own activity, and every role acts through your account, so troy-mode's issues and comments send you no notification. troy-mode still tells you in chat what waits for you. If writing an issue fails, troy-mode notes it, tells you, and goes on; the next run puts the issue right.
