# Plan: tstack's next batch, after recipe-menu v0.2.0

| | |
| --- | --- |
| Plan | F17's steps 3 and 4 with the `interrogate` replay, the seven rules for every project from recipe-menu's v0.2.0 retrospective (tstack #146 to #152), and tstack issue #145 |
| Version | 1.9 |
| Date | 2026-12-09 |
| Status | Approved by Troy on 2026-11-30 ("全按推荐"), with D296 to D303, every recommended answer, the requirement text proposals P1 to P8 as written, and the budget of $217.20 to $424.40. Requirements 1.74 records the decisions; each P lands with the step that section 6 names. Version 1.1 records S1's status in section 5.1, 1.2 S2's, 1.3 S3's, 1.4 S4's, 1.5 S5's, 1.6 S6's, 1.7 S7's, 1.8 S8's, and 1.9 the statuses of S9 and S10 with the batch's spend. |
| Source of truth | This English file. [`plan-after-v0.2.zh-CN.md`](plan-after-v0.2.zh-CN.md) is the Chinese mirror. |

## 1. Scope

recipe-menu released v0.2.0 on 2026-11-29, and its retrospective proposed changes ([the report](https://github.com/ZJUCao/recipe-menu/pull/144#issuecomment-7268694963)). Troy picked every recommended proposal ("全按推荐"). Proposals 1 and 6 became recipe-menu's own rules, P01's change and P02, which need nothing from tstack; proposal 4 was not picked; 9d, three engine faults, is tstack issue [#145](https://github.com/ZJUCao/tstack/issues/145). For each of the seven proposals for every project, 2, 3, 7, 8, 9a, 9b, and 9c, recipe-menu's Architect (AR6) proposed an enforcement, Troy approved every point as recommended on 2026-11-29 ([Troy's approval](https://github.com/ZJUCao/recipe-menu/pull/144#issuecomment-7269098700)), and each became a tstack issue, #146 to #152, each a new R rule. Troy also deferred F17's step 3 (the test-behavior card, D164), its step 4 (`reflect` in the retrospective, D166), and the `interrogate` replay (D167) until after v0.2, and chose on 2026-11-29 to plan them with these rules, so that each role's exam cases run once, under one plan and one budget.

**What this plan decides, and what it does not.** Each issue's rule text and its "How" are Troy's decisions: this plan builds them as written and does not ask again. It decides what the issues leave to tstack: the rules' R IDs, where each rule's words for a role live, which changes share a PR so that a case runs once, the order, the #145 faults, F17's place in the batch, and the budget. Where an issue names a file that this plan does not change, section 4 says why.

This plan:

1. lists the items with their issues and evidence (section 2);
2. says how the steps are grouped, where each rule's words for roles live, and which exam cases each step reaches (section 3);
3. gives, for each item, what tstack builds beyond the issue's text, to the level that a separate agent can write the tests from the issue and this plan (section 4);
4. gives the steps in order, with their files, roles, cases, costs, tests, and planted bugs, and the total budget (section 5);
5. lists the requirement text (section 6), the issues (section 7), what is still uncertain (section 8), and the decisions for Troy (section 9).

**Why a plan of its own.** The items change nine features' designs, F02, F03, F04, F06, F07, F08, F09, F15, and F18, besides F17's own steps. A section in the F17 design would widen F17, whose row is about pstack skills, to seven rules and three engine faults; a section in each feature's design would split one approval and one budget across nine documents. So this plan sits beside the designs, holds the decisions and the costs in one place, and each step, when it builds, writes its change into the feature designs it belongs to, as F17's steps did (F17 design section 14). F17's design stays the source for the card's lines, `reflect`, and the replay; this plan only schedules them.

The facts come from the repository at `d75ca7e` (plugin 0.21.0, requirements 1.73, instruction hash `cfdeb6d460d2`), the retrospective, tstack #145 to #152, `ZJUCao/recipe-menu`'s PRs and issues read through `gh`, and the role exam's case logs in `D:\Troy\troy-mode-work\cases\`. No probe and no model run was needed: this plan spent $0. A bare `#<n>` is a PR or issue of `ZJUCao/recipe-menu`; tstack's are written `tstack #<n>`.

## 2. The items

| Item | Issue and R ID | Evidence | Step |
| --- | --- | --- | --- |
| Waits that end when Troy answers | tstack #145, fault 1 | W6 on #144 stayed until the next troy-mode heading; W4 stayed after #144 merged | S1 |
| A role runs only the PR's tests when the full suite is slow (proposal 3) | tstack #147, R26 | `hooks.log: background` 4 times (#130, #151 twice, one review run): the suite takes 160 to 167 seconds, over a role's 120-second command limit | S2 |
| Review findings left to a later PR become follow-ups (proposal 2) | tstack #146, R25 | 21 groups of deferred work in 14 PRs, 14 still not done, such as F11-T32 never checking that `--help` writes nothing to the error stream (#105) | S3, S4 |
| F17 step 3: `principle-test-behavior-not-implementation` for TE1, TE3, TE4, and TM2 | F17 D164 | F17 design 2.2: tests that check less than their case (#17 to #89, #105, #117, #119) or more (#105, #115) | S4 |
| A bug whose fix changes approved documents is planned in one PR (9b) | tstack #151, R30 | #145's fix took 7 PRs (#146, #148 to #152, and the changelog) and two waits for Troy (W6 on #144, W2 on #146) | S5 |
| The Test Manager rules on a test found wrong after the tests merged (9c) | tstack #152, R31 | #131 fixed F16-T16 after stage 5 with no ruling: `brief` refuses TM4 in a test-fix PR | S5 |
| `merged_by: f07` for `[docs] Change the architecture for B145` | tstack #145, fault 2 | Troy approved #146 as an architecture PR (W2), as #135 for B132 before it | S5 |
| `brief --task AR6` takes only the next R ID | tstack #145, fault 3 | All seven proposals were briefed as R25 | S5 |
| A bug's test PR carries a model fix, which CI applies (proposal 7) | tstack #148, R27 | Each bug's PR A took 3 rounds (#136, #151): tests that could not fail, a test tied to internal file layout, and a check that no correct fix could pass; a model fix ended #151's loop | S6 |
| A `[version]` PR raises the version before the version tests (proposal 8) | tstack #149, R28 | #139: `--version` printed 0.1.0 in v0.2's version tests; `check-run` flagged the version-only change of #141 (R16) | S7 |
| Troy can accept a version without some device-test scenarios (9a) | tstack #150, R29 | Troy accepted v0.2.0 without v0.2-S17 to v0.2-S19; PM4 would have set "Usable on Troy's devices" against R13 | S8 |
| F17 step 4: `reflect` in the retrospective | F17 D166 | F17 design 2.4: four lessons that v0.1's retrospective missed | S9 |
| F17's `interrogate` replay | F17 D167 | F17 design 2.5 | S10 |

Not in this plan: proposals 1 and 6, which recipe-menu runs as its own rules; proposal 4, not picked; the TM1 and TM7 half of the test-behavior card (F17 design 6.3); and the card for TE2 (D296).

## 3. How the steps are grouped

**What a step costs.** The role exam runs only the cases whose inputs change: the role's agent file, `common.md`, the case's rendered brief, and the skills and the plugin templates those reach (F17 D163, tstack #140). So the price of a rule is set by where its words for a role live:

- a line in `common.md` runs all twelve cases;
- a line in an agent file runs every case of that role, whatever task it is about;
- a card row or a brief sentence runs only the cases of the tasks and contexts it renders in.

Every case is one stage of a feature, except te-helper-docs, a rule's test cleanup (TE6 on P01): no case is a bug, a bug's plan PR, a test-fix PR, AR4, AR6, AR8, CR2, TM4, TM5, or a release step.

**Where the rules' words for roles live (D297).** The issues list the agent files that their rules touch, as AR6 found them. This plan puts each rule's words for a role in a brief sentence for the task and context it serves, as F17's card table does (F17 D162), and changes no agent file and not `common.md`. Then only R25's words, which every review gets, and F17's card reach a case. Putting them in the agent files instead would run ten cases, $200.60 to $401.20 more (D297).

**Templates the cases lack.** A plugin template counts for a case when the case's project has no copy of it (tstack #140). Every case project holds copies of `progress.md`, `pull-request.md`, `rules.md`, and `version-test-plan.md`, so the rules' changes to those reach no case. No case project holds `device-test-issue.md`, `progress-issue.md`, or `idea-issue.md`, and the oldest lack `summary-for-troy.md`: a change to one of those would put every case in the exam. No step plans one; a step that finds it needs one stops and asks Troy (section 8).

**Which cases each step reaches.**

| Step | Files in the instruction set | Cases whose inputs change |
| --- | --- | --- |
| S1 | None: `status.py`, `github.py`, `retro.py`, and the skill outside its two role sections | None, and the instruction hash stays |
| S2 | `checksteps.py`, `brief.py`, `teambrief.py`, `rules.md` | None expected: the change acts only when `reports/junit.xml` shows a run above 100 seconds, and no case project has that file (recipe-menu ignores `reports/`, checked at te-plan-asserts' commit `354b317`) |
| S3 | `progress.md`, `pull-request.md` | None expected: every case project has its own copies |
| S4 | `cards.py`, `brief.py`, `rules.md`, and the card `skills/principle-test-behavior-not-implementation/` | te-plan-asserts (TE1, the card's target), tm-test-review (TM2: the card and R25), ar-design-review and ar-error-review (AR2: R25), cr-mock-review and cr-test-review (CR1: R25) |
| S5 | `brief.py`, `rulebrief.py`, `rules.md` | None expected: every new line renders only for a bug, a bug's plan PR, a test-fix PR, AR4, TM4, TM5, or AR6 |
| S6 | `brief.py`, `checksteps.py`, `pull-request.md`, `rules.md` | None expected: the new lines render only for bug PR A and TM5 |
| S7 | `rules.md`, `pull-request.md`, and the templates' `README.md` | None expected: no role runs in the `[version]` PR, and every case project has its own copies |
| S8 | `rules.md`, `version-test-plan.md` | None expected |
| S9 | None | None, plus the replay |
| S10 | No PR | None |

So the six cases of S4 run once each. No other case runs: not the Developer's, the Interface Designer's, te-helper-docs, or tm-plan-expected. Each step runs `troy_exam.py affected --base origin/main` on its own commit; a case that it names and this table does not stops the step, which then asks Troy with the new figure.

## 4. The designs

Each R rule's text, type, and "How" are its issue's, as Troy approved them; the tests come from the issue and this section together. This section gives what tstack adds or settles.

### 4.1 Waits that end when Troy answers (tstack #145 fault 1, D301)

**Cause.** `status` takes the wait from the open PR's last troy-mode comment. When the current work has no open PR, it carries the progress file's "Waiting on Troy" text for as long as the work stays the same (`status.py`, `_waiting`). After #144 merged, `next` was `tag` with no PR, so #144's W4 text carried on. And an escalation that Troy answers in chat stays the PR's last troy-mode comment until the next heading.

**Change.**

1. A carried wait whose text names `PR #<n>` is dropped when PR `<n>` is no longer open.
2. A new comment heading, `Answer from Troy: <the escalation's trigger>`, followed by Troy's words as Troy wrote them. The main session posts it, as soon as Troy answers an escalation in chat, where the escalation was posted: the PR, or the bug's issue. It is a troy-mode heading, so the wait ends, and it counts neither as a round nor as Troy's own comment. The retrospective's wait hours end at it.
3. An escalation that was posted only in chat is cleared with `status --waiting ""`, as today; the skill now says so.

**Files.** `troyflow/status.py`, `github.py`, `retro.py`; the skill's sections "Comments" and "Escalation"; F07 design 8.4 and 9, F18 design 4. None is in the instruction set.

### 4.2 R26: role checks on a slow suite (tstack #147)

As the issue gives it: the time from `reports/junit.xml` (a team reads the main checkout's), above 100 seconds the brief of a code task names only the PR's tests, by the ID at the start of each test's name and the test files the PR changes, the role writes `reports/junit-pr.xml` and runs `troy-check code --worktree` on it without `--coverage`, and the brief's report gains a second list of checks for the main session. tstack settles:

- **Which tasks.** Every task of `checksteps.CODE_TASKS`: DV1 to DV5, TE1 to TE6, TM2 to TM4, and CR1. The sentence that tells the role so is part of the Task field only above the limit.
- **The main session's list** is a new key of the brief's report, `main_checks`, with the pack's full steps as today's brief gives them; the skill's section "Local checks" runs them with a time limit of 10 minutes or in the background.
- **No time, no change.** Without the file, or at 100 seconds or less, every brief is as today, with a note in the report when the file is missing.

**Files.** `troyflow/checksteps.py`, `brief.py`, `teambrief.py`, a JUnit time reader; the skill's sections "Local checks" and "Running a role"; `troy-mode/templates/rules.md` and its mirror (R26's row); F07 design 6.1 and 16, F03 design 8.3.

### 4.3 R25: follow-ups (tstack #146)

As the issue gives it, with Troy's decisions D1 to D3 there: the `Outside this PR:` block apart from the findings, IDs `#<PR>.<n>`, the `Follow-ups:` line in a later PR's Why, which its reviewers check, the `Follow-up dropped:` heading, a note for a later feature taking one over, the lists in `status`, the progress file, and the retrospective, and the open follow-ups resolved before the release test. tstack builds it in two steps:

- **S3, the engine and the skill.** `followups.py` reads the block from troy-mode's review comments. The list lives on GitHub: anything kept on Troy's PC is only a view that `status` can rebuild from the PRs' comments, as the progress file is (F07 D58). It changes `status.py`, `progress.py`, `retro.py`, `releases.py` (the release step that resolves open follow-ups before the release test), `notecmd.py`, `github.py`, `issuedata.py`, `cli.py`; the skill's sections "Comments", "One stage" step 5, "Retrospective", and "Version release", and a new section "Follow-ups"; and the progress and pull-request templates. Until S4, a review that writes no block simply gives no follow-up.
- **S4, the reviewers' words.** One sentence for each review task, AR2, AR8, CR1, CR2, and TM2, in the brief, not the agent files (D297): "List the work that you leave to a later PR under `Outside this PR:` after your findings, one line each with the change, the file and line or the section, and the role that makes it; never as a finding. For each follow-up that Input names as done by this PR, check that it is done; one that is not is a blocking finding." Later rounds get the PR's recorded follow-ups in Input, marked "already recorded". R25's row lands with S4, when the rule is whole.

recipe-menu's 14 old open groups are recorded once there after its upgrade (the issue's D3); tstack does nothing for them.

### 4.4 F17's test-behavior card (F17 D164), and proposal 7 (D296)

**The card** is F17's step 3 as F17 design section 6 gives it: card table rows for TE1, TE3, TE4, and TM2 with the lines of its section 6.1, the target te-plan-asserts, tm-test-review not worse, and its stop rule: when te-plan-asserts' base passes 5 of 5 on `main`, the trap is not live, the card does not merge, and a new case comes first with its own cost for Troy (F17 design 6.2). It shares S4 with R25's reviewer words, so tm-test-review runs once (D298). If the card misses its target, the card is reverted in full, as a hillclimb attempt is (F16 design 8.3), and R25's words stay when the other five cases are not worse.

**Proposal 7 stays out of step 3 (D296).** As Troy approved it in tstack #148, the model fix is a patch in the bug's test PR that CI applies, a Hard rule, not a card. Its words for roles render only in bug PR A and TM5, which no case covers, so joining S4 would tie a $0 change to S4's exam and its stop rule. It is S6. The card for TE2 waits for a TE2 case, as TM1's half waits for a TM1 case (F17 D170): #136 and #151 are the instances that would build it.

**Files.** `troyflow/cards.py`, `brief.py`; requirements 4.1 (F17's P3).

### 4.5 R30, R31, and the two other faults of tstack #145 (D300, D302)

**R30: one plan PR for a bug that changes approved documents (tstack #151).** As the issue gives it: TM5's third outcome, AR4's plan on `troy-mode/b<n>-plan` with the ADR and the architecture change and Troy's three options, IF2 and TM1 on the same branch with AR2's review and IF3's answers, Troy asked once on the finished PR, PR A with the reproduction test and the changed existing cases, and PR B. tstack settles:

- **Words for roles** in brief sentences for the bug's contexts (D297): TM5's third outcome; AR4, IF2, TM1, AR2, and IF3 in the plan PR; TE2's changes to existing cases in PR A. No agent file changes. The issue's optional CR2 change is left out: CR2's findings already go to TM5, which now names the documents.
- **The plan PR's title** says whether Troy decides: `[docs] Change the architecture for B<n>` when the plan changes the architecture, which waits for Troy (W2, D300), else `[docs] Change the documents for B<n>`, which troy-mode merges after AR2's review, unless it reverses a decision of Troy's: then it waits as W6, as the issue says.
- **The engine.** `brief` allows AR4, IF2, TM1, AR2, and IF3 on a bug in its plan PR, and refuses TE2 while the plan PR is open; `status` gives the plan PR before PR A; troy-check's `DOCS_SUMMARIES` asks R22's summary of the plan PR.

**R31: the Test Manager rules on a test found wrong after the tests merged (tstack #152).** As the issue gives it: TM4 in a feature's test-fix PR once stage 4 has merged, the accepted feature's included, with the issue's TM4 sentence and its sentence after the implementation merged; the recording in TM4's Summary, `status --note`, and the test-fix PR's Why. The issue's change to TM4's "When" in the agent file is left out (D297): the brief's sentence says who raised it.

**#145 fault 2: who approves an architecture change PR (D300).** `status` gives `merged_by: troy` for `[docs] Change the architecture for <ID>` when `<ID>` is a feature or a bug, and keeps `f07` for a P rule's, whose change Troy approved in the rule's proposal (F09 D82). R30 already makes a bug's plan PR Troy's one decision; D300 does the same in the requirement change flow: AR4's architecture change goes straight into its PR, which waits for Troy (W2), in place of the escalation message before it. The Product Manager's wait W2 becomes "The architecture, and each change of it outside a rule Troy approved".

**#145 fault 3: provisional R IDs (D302).** AR6 for a rule for every project accepts any R ID from the next free one on, and its Task adds: "<ID> is a provisional ID for this proposal; tstack gives the rule its ID when it builds it." The skill gives each proposal of one retrospective its own provisional ID, in order, and the tstack issue's title names the proposal. An R ID below the next free one must be in the table, as today.

**Files.** `troyflow/brief.py`, `rulebrief.py`, `state.py`, `nextstep.py`; `troycheck/summary.py`; `troy-mode/roles/product-manager.md` (W2, W6); the skill's sections "Bug fix", "Security review" step 5, "Failures and bugs", "Requirement change", "Side PRs", "Merging", and "A rule for every project"; `rules.md` and its mirror (R30's and R31's rows); the guide's pages 03, 06, and 08; F04, F07 (8.6, 8.7, 11.1, 11.2), and F09 (D83) designs; requirements 3.3, 5.2, 5.3, and 5.7 (P2, P3, P4, P7).

### 4.6 R27: the model fix (tstack #148)

As the issue gives it: TE2 fixes the bug in a copy outside the repository and saves `reports/model-fix.patch`; the main session puts the patch into a `## Model fix` section of the PR description, refreshed each round; a new step of each pack's CI job, for `[B<n> A/B test]` titles, writes the patch from the description with `troy_check.py model-fix`, applies it, runs the tests, and reverses it; `troy-check code --model-junit` fails a bug's test PR with no patch, no run, a failed test of the bug, or a failed test that must pass; R20 skips the patch block; TM2 and CR1 run the patch again and, where the design leaves a choice open, try a second fix. tstack settles:

- **Words for roles** in brief sentences for bug PR A (TE2, TM2, CR1) and for TM5, which says what the model fix must do (D297). The agent files do not change.
- **The packs' CI jobs** change in `troy-mode/lang/python/` and `troy-mode/lang/cpp/`, outside the instruction set; projects get them, and troy-check's new command, with the upgrade. A project that edited its `troy-mode.yml` resolves the conflict by hand, as the issue says.

**Files.** `troycheck/modelfix.py` (new), `cli.py`, `testpolicy.py`, `markers.py`; both packs' `workflow-job.yml` and README; `troyflow/brief.py`, `checksteps.py`; `pull-request.md` and its README; `rules.md`; the skill's section "Bug fix"; the guide's pages 04 and 08; F02, F03, and F07 designs; requirements 5.3 (P3).

### 4.7 R28: the `[version]` PR (tstack #149)

As the issue gives it: the version files (the pack's build file and `[version] files` in the config), the `[version]` PR kind, troy-check's `version.py` with its three checks, R16's new Enforced by, the release step `version` before the version tests and for patches, and the engine's `raise-version`, with no role run and no review. tstack settles nothing more; no role's words change, so no case runs. The C/C++ skeleton gains `VERSION 0.1.0`, so a new C/C++ project has a version file; an existing one without it fails at its first release until a `[refactor]` adds it, as the issue says.

**Files.** troy-check: `titles.py`, `classify.py`, `pr_rules.py`, `config.py`, `cli.py`, `version.py` (new), and `config.default.toml`; troyflow: `releases.py`, a `raise-version` module, `cli.py`; `troy-mode/lang/cpp/CMakeLists-project.txt` and the packs' READMEs; the skill's section "Version release" and `product-manager.md` (PM4); `rules.md`, the templates README, and `pull-request.md`; F02, F03, F06, F07, and F08 designs; requirements 5.5 and R16 (P1, P5).

### 4.8 R29: an acceptance without some device-test scenarios (tstack #150)

As the issue gives it: `accept-version --not-run <IDs>|none` and `--notes-zh-file`, the statuses written by the engine, the `Not run:` line on Troy's acceptance comment, `release.unticked` and `release.not_run`, the later device test on Troy's request with `--device-test --ran`, and the lists in `status`, the progress file, and the retrospective. tstack settles:

- **The checklist** that the later device test opens is rendered by `issuetext.py`. `device-test-issue.md` does not change: no case project has a copy, so a change to it would run every case (section 3).
- **PM4** loses its status edit and keeps its report to Troy, in `product-manager.md`, which no case reads.

**Files.** troyflow: `acceptversion.py`, `cli.py`, `versions.py`, `releases.py`, `status.py`, `github.py`, `issuesync.py`, `issuetext.py`, `issuedata.py`, `retro.py`, `progress.py`; `product-manager.md` (PM4, W4); the skill's release steps and a part "Later device test"; `rules.md` and `version-test-plan.md` with their mirrors; the guide's pages 05 to 08; F08 and F15 designs; requirements 3.3 and 5.5 (P2, P5).

### 4.9 `reflect` in the retrospective (F17 D166)

As F17 design section 8 gives it, unchanged: `retro --tag <tag> --digest`, `reflect`'s three lenses and its synthesizer as read-only subagents, troy-mode's routing of their output, and the replay of v0.1's records as its check, which passes when the proposals name at least two of the four lessons that v0.1's retrospective missed. It comes after S3 and S8, which also change `retro.py`. F17's P3 lands the `reflect` row of requirements 4.1, and its P5 item 7 of 5.5, together with this plan's P5.

### 4.10 The `interrogate` replay (F17 D167)

As F17 design section 9 gives it, unchanged: `interrogate`'s adversaries on F15's design 1.0 and F14's design 1.0, in scratch copies, with no write to GitHub. It passes when a verified finding names #118's line-end fault or one of #103's two file layouts. No PR unless it passes; then F17's later PR adds it, with its own cost for Troy.

## 5. The steps

### 5.1 Order and costs

Each step is one PR with one commit, except S10, a probe. S1 comes first. S2 to S8 each change the instruction set, at least the rules template, so they run one at a time, each once no other such PR is open (F17 design 12.4). S9 follows S8. S10 can run beside any of them, in its own session. Each code PR raises the plugin's minor version from 0.21.0 as it merges; S1, a fix, raises the patch to 0.21.1. R IDs are fixed now, in issue order (D299).

| Step | What | Items | Roles whose briefs change | Cases re-run | Exam, low | Exam, high | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | Waits that end when Troy answers | #145 fault 1 | None | None | $0 | $0 | Built in tstack PR #154 (plugin 0.21.1): written and checked by tests, $0 spent; not yet used on a real project |
| S2 | Role checks on a slow suite | R26 (#147) | Every code task, only above 100 seconds | None | $0 | $0 | Built in tstack PR #156 (plugin 0.22.0): written and checked by tests, $0 spent, no exam case affected; not yet used on a real project |
| S3 | Follow-ups: the engine and the skill | R25 (#146), part 1 | None | None | $0 | $0 | Built in tstack PR #158 (plugin 0.23.0): written and checked by tests in the engine and the skill, $0 spent, no exam case affected; reviewers do not write the block until S4; not yet used on a real project |
| S4 | Briefs for reviews and tests | F17 step 3, R25 part 2 | TE1, TE3, TE4, TM2, AR2, AR8, CR1, CR2 | te-plan-asserts (target), tm-test-review, ar-design-review, ar-error-review, cr-mock-review, cr-test-review | $187.20 | $374.40 | Built in tstack PR #160 (plugin 0.24.0): written, checked by tests and by role exam 2026-12-01-2 (te-plan-asserts from 3 of 5 to 5 of 5 and tm-test-review from 4 of 5 to 5 of 5, the four Architect and Code Reviewer cases not worse), $273.79 spent; not yet used on a real project |
| S5 | A bug's plan PR, test-fix rulings, architecture approvals, provisional R IDs | R30 (#151), R31 (#152), #145 faults 2 and 3 | TM4, TM5, AR4, IF2, IF3, TM1, AR2 on a bug, TE2, AR6 | None | $0 | $0 | Built in tstack PR #162 (plugin 0.25.0): written and checked by tests, no exam case affected, $0 spent; not yet used on a real project |
| S6 | The model fix | R27 (#148) | TE2, TM2, CR1 on bug PR A, TM5 | None | $0 | $0 | Built in tstack PR #164 (plugin 0.26.0): written and checked by tests, no exam case affected, $0 spent; the model fix ran on the bug PRs of the Python and C/C++ sample projects in tstack's CI; not yet used on a real project |
| S7 | The `[version]` PR | R28 (#149) | None | None | $0 | $0 | Built in tstack PR #166 (plugin 0.27.0): written and checked by tests, no exam case affected, $0 spent; not yet used on a real project |
| S8 | An acceptance without some device-test scenarios | R29 (#150) | None | None | $0 | $0 | Built in tstack PR #168 (plugin 0.28.0): written and checked by tests, no exam case affected, $0 spent; not yet used on a real project |
| S9 | `reflect` in the retrospective, and its replay | F17 step 4 | None | None, plus the replay | $15.00 | $25.00 | Built in tstack PR #170 (plugin 0.29.0): written and checked by tests and planted bugs, no exam case affected; the replay of recipe-menu v0.1's records found 2 of the four lessons #94 missed (tests that check less than their case, and waits for Troy and stops), $12.86 spent; not yet used on a real project |
| S10 | The `interrogate` replay | F17 D167 | None | None, no PR unless it passes | $15.00 | $25.00 | Replayed on F15 1.0 and F14 1.0 (design 0.1 before review): failed, with 8 verified findings but none on #118's line ends or #103's two layouts; $21.07 spent; not part of the Architect's review (dropped until a later version shows a design fault that the next stage found again, F17 D170) |

**The figures.**

- **S4.** A first round with a fresh base is 10 runs of each case and one judge pass of $2.00 each. From the case logs, per run: ar-design-review $2.81, ar-error-review $2.98, cr-mock-review $2.03, cr-test-review $2.87. The logs hold no run of te-plan-asserts or tm-test-review, so these use the medians of exam 2026-11-17-2, $4.42 and $2.41, as F17 design 6.2 did. First round: $46.20 + $26.10 + $30.10 + $31.80 + $22.30 + $30.70 = $187.20; second rounds double it: $374.40. The exam's own estimate, with the pilot's medians for the two cases without logs, is $144.90 for the first round; its guard pauses at 1.5 times that, and Troy's yes to the plan covers the pause up to $374.40.
- **S9 and S10.** F17 design 8.3 and 9: about $15 to $25 each; S10 is about $20, two adversaries on each of two designs at about one AR2 run each ($2.79 to $2.95), plus the verification runs.
- **The other steps** reach no case (section 3), so their exams, where the instruction set changes, cost $0.

### 5.2 Tests and planted bugs

Each step follows tstack's build process: a separate agent writes the tests from the issue and this plan before the code, each test is run against the old code first, and the counts go in the PR's description; then bugs are planted one at a time, and each must fail a test. Each rule's step also updates the tests that pin R24 as the last R row.

| Step | The tests cover | Planted bugs include |
| --- | --- | --- |
| S1 | A carried wait that names a PR no longer open is dropped, and one whose PR is open, or that names no PR, is kept; `Answer from Troy:` ends the wait and is neither a round nor Troy's comment; a later `Waiting for Troy:` after it waits again; the retrospective's wait hours end at it | The wait dropped while its PR is open; the answer read as Troy's comment; the heading missing from troy-mode's own; the answer ending a wait on another PR; the hours running to the next heading |
| S2 | The time from `reports/junit.xml`, and a team's from the main checkout; no file means the full suite and a note; at 100 seconds the brief is as today, above it only the PR's tests by ID and changed files; `reports/junit-pr.xml` and `troy-check code --worktree` without `--coverage`; `main_checks` holds the full steps; non-code tasks unchanged | `>=` for `>`; the role's own report read as the time; the role told to write `reports/junit.xml`; coverage kept for the role; `main_checks` missing a step; a team reading its own worktree's report |
| S3 | The block read from a review comment and its lines numbered `#<PR>.<n>` in posting order; a `Follow-ups:` line closing them at merge, and a name matching no open follow-up reported; `Follow-up dropped:` and a note taking one over; `status`, the progress line, and `retro`'s opened, closed, dropped, and open; the release step before the release test while one is open; deferral words outside a block listed by `retro` | Findings after the block read as follow-ups; IDs counted per round instead of per PR; a closed PR's line closing before merge; dropped follow-ups listed as open; the release step skipped with one open |
| S4 | F17 design 12.2's row 3: the card for TE1, TE3, TE4, and TM2 only, and TM1's brief unchanged; R25's sentence in AR2, AR8, CR1, CR2, and TM2 only; recorded follow-ups in a later round's Input | The card in TM1's or TE6's brief; TE3 left out; R25's sentence in an author's brief; the sentence missing from AR8 or CR2; the "already recorded" mark missing |
| S5 | TM5's third outcome; AR4, IF2, TM1, AR2, and IF3 allowed on a bug in its plan PR and TE2 refused while it is open; `status` giving the plan PR before PR A; `merged_by` troy for `... architecture for F12` and `... for B145`, f07 for `... for P03` and `[docs] Change the documents for B145`; TM4 in a test-fix PR after stage 4, an accepted feature's included, and refused before stage 4 and in stage 6 without a title; AR6 taking the next R ID and later ones as provisional, and refusing a gap below it | TE2 allowed while the plan PR is open; troy for a P rule's PR; TM4 allowed before stage 4; `next` skipping the plan PR; a gap below the next R ID accepted; the provisional sentence on an existing rule |
| S6 | The issue's tests: `model-fix` writing the patch from the description and refusing paths outside source and dependencies; `--model-junit` failing each of its four cases; R20 skipping the block; the brief sentences in bug PR A only | The patch applied but not reversed; a path outside source accepted; `--model-junit` passing with no run; the sentence in PR B's brief |
| S7 | The issue's tests: a `[version]` PR that changes a non-version line, misses a file, or lowers the version fails; a release PR with a stale file fails; another PR that changes a version fails; R16 silent on a `[version]` PR's version line only; the step skipped when the files hold the tag; `raise-version` reporting other files with the old version | `v0.2.0` compared with `0.2.0`; a dependency added beside the version passing; R16 silent on every `pyproject.toml` change; the step after the version tests; a patch release without the step |
| S8 | The issue's tests: `--not-run` refusing an ID that is not Troy's and notes in one language; the result cells in both languages; the statuses raised only with nothing left unrun; the later device test's checklist and its row; `device-test-issue.md` unchanged | Statuses raised with a scenario unrun; the Chinese notes copied from English; old rows read in the new form; the checklist holding every scenario |
| S9 | F17 design 12.2's row 4 | F17 design 12.2's row 4 |

No trial on `ZJUCao/troy-mode-trial`: the role exam checks the roles' briefs where a case reaches them, the tests check the engine and troy-check, and S9's replay checks the retrospective (as F17 D169 chose). recipe-menu's v0.3 is the first real use of each step.

### 5.3 Waits and what Troy approves

- **Troy's yes to this plan** approves D296 to D303, P1 to P8, and the budget: up to the high figure of each step, $424.40 in all. A step whose cost would pass its high figure, or whose `affected` names a case that section 3 does not, stops and asks Troy with the new figure. S4's stop rule (section 4.4) is outside this budget: a new case would come with its own cost for Troy.
- **S1 goes first, under Troy's standing yes of 2026-11-22** for small issues on the recommended option: it fixes an engine fault, costs $0, needs no requirement text, and stays outside the instruction set.
- **Troy approved the plan on 2026-11-30** ("全按推荐"). This plan's PR records it: requirements 1.74 with the decisions, and F17 design 1.3, whose section 12.4 points at this plan for steps 3 and 4 and the replay. Each P lands with the step that section 6 names, and each issue closes with the PR that completes its rule.
- **Status.** After each step, requirements 7.2 says how far it goes, for example for S5: "A bug's plan PR, the Test Manager's rulings on test fixes, and Troy's approval of an architecture change PR are written and checked by tests; not yet used on a real project." A row says "Used on a real project" only after recipe-menu used it. This plan's own Status column follows each step.

### 5.4 The budget

| | Low | High |
| --- | --- | --- |
| S4, the role exam of the card and R25's words | $187.20 | $374.40 |
| S9, the replay of `reflect` | $15.00 | $25.00 |
| S10, the `interrogate` replay | $15.00 | $25.00 |
| S1 to S3 and S5 to S8 | $0 | $0 |
| In all | $217.20 | $424.40 |

Above Troy's $60 line, so it needs Troy's yes. F17's step 3, step 4, and the replay alone were $102.30 to $194.60 of it (F17 design 12.1, with the replay's "about $20" taken as $15 to $25); R25's words for the reviewers add $114.90 to $229.80, the four Architect and Code Reviewer cases. With D297's option B, the agent files, the total would be $417.80 to $825.60.

## 6. Requirement text (proposals)

F17's approved proposals P3 (the rows of requirements 4.1) and P5 (item 7 of 5.5) land with S4 and S9 as F17 design 11 says; they are not repeated here. Status changes are not requirement changes. This plan's proposals:

| # | Where | Proposed text | Decision | Lands with |
| --- | --- | --- | --- | --- |
| P1 | Section 6, the rules table | Seven new rows, R25 to R31, each with the English rule, type, and Enforced by that Troy approved in its issue, tstack #146 to #152, the provisional "R25" replaced by its ID (D299). R16's Enforced by becomes: "Architect. CI flags every change to dependency files, except a `[version]` PR's change of the version line (R28)." | D299 | Each row with its step; R16 with S7 |
| P2 | 3.3, items 2 and 4 | Item 2: "Each project's overall architecture, and each later change of it, except a change that a rule Troy approved already holds (5.8)." Item 4 adds: "Troy may accept a version without running some of Troy's scenarios; its features then keep their statuses until a later device test, which Troy asks for, passes those scenarios (R29)." | D300, R29 | S5 and S8 |
| P3 | 5.3 | Step 2 adds: "It passes with the model fix that its PR carries, which CI applies (R27)." A new paragraph after step 3: "When a bug's fix needs an approved document to change, the Architect plans every document and test change in one run, and one documents PR holds them ahead of PR A. Troy decides once, on that PR, when it changes the architecture or a point Troy decided (R30)." | R27, R30 | S6 and S5 |
| P4 | 5.2: after the Architect's checklist, and "Disputed tests" | A new paragraph, "Follow-ups": "A review lists the work it leaves to a later PR apart from its findings. troy-mode keeps each as a follow-up until a merged PR names it, a note for a later feature takes it over, or troy-mode drops it with a reason (R25)." "Disputed tests" becomes: "The Developer or a reviewer raises it, also after the feature's tests merged. The Test Manager rules before the test or the code changes (R31)." The rest stays. | R25, R31 | S4 and S5 |
| P5 | 5.5 | A new item before the version tests: "Each release first raises the project's version to its tag in a `[version]` PR (R28)." Item 4, the release test, adds: "Troy may accept without running some scenarios; the acceptance record names them (R29)." Item 7, as F17's P5 has it, adds: "Before the release test, troy-mode resolves the open follow-ups, and the retrospective lists them (R25)." | R25, R28, R29 | S3, S7, S8 |
| P6 | 5.6, the row "Each stage" | What runs: "The current feature's tests. When the full suite takes more than 100 seconds, a role runs only the PR's tests, and the main session runs the full suite (R26)." | R26 | S2 |
| P7 | 5.7, first item | Adds: "A change of the architecture waits for Troy as its own PR, which Troy approves as in 3.3." | D300 | S5 |
| P8 | 7.2, the descriptions of F02, F03, F04, F07, F08, and F15 | Each gains one clause with its rule or decision: F02, the `[version]` check and the model-fix check (R27, R28); F03, the packs' model-fix step and the C/C++ version (R27, R28); F04, the rules' words for roles come through the brief (D297); F07, waits that end when Troy answers (D301), follow-ups (R25), role checks on a slow suite (R26), a bug's plan PR (R30), test-fix rulings (R31), Troy's approval of an architecture change PR (D300), and provisional R IDs (D302); F08, the `[version]` PR and an acceptance without some scenarios (R28, R29); F15, the later device test's checklist (R29). | All | Each with its step |

No other requirement text changes.

## 7. Issues from the retrospective

| Issue | Proposal | R ID | Step |
| --- | --- | --- | --- |
| [tstack #145](https://github.com/ZJUCao/tstack/issues/145) | 9d, three engine faults | None | S1, S5 |
| [tstack #146](https://github.com/ZJUCao/tstack/issues/146) | 2, follow-ups | R25 | S3, S4 |
| [tstack #147](https://github.com/ZJUCao/tstack/issues/147) | 3, role checks on a slow suite | R26 | S2 |
| [tstack #148](https://github.com/ZJUCao/tstack/issues/148) | 7, the model fix | R27 | S6 |
| [tstack #149](https://github.com/ZJUCao/tstack/issues/149) | 8, the `[version]` PR | R28 | S7 |
| [tstack #150](https://github.com/ZJUCao/tstack/issues/150) | 9a, an acceptance without some scenarios | R29 | S8 |
| [tstack #151](https://github.com/ZJUCao/tstack/issues/151) | 9b, one plan PR for a bug that changes documents | R30 | S5 |
| [tstack #152](https://github.com/ZJUCao/tstack/issues/152) | 9c, the Test Manager's ruling after the tests merged | R31 | S5 |

recipe-menu's session opened #146 to #152 on 2026-11-30 at 04:51 UTC, one per proposal; this plan opened none. Proposals 1 and 6 run in recipe-menu as P01's change and P02, with `.github/workflows/project-rules.yml`, so tstack changes nothing for them.

## 8. What is still uncertain

- **Whether te-plan-asserts' trap is live** on `main`. Its base passed 4 of 5 in exam 2026-11-17-2 at an older hash. If its base passes 5 of 5 in S4's exam, the card does not merge, and a new case from v0.2's tests comes first, at a cost Troy decides then (F17 design 6.2).
- **Two changes in one exam.** S4 measures the card and R25's words together on tm-test-review. If that case gets worse, the cause is not separable without a second exam, which would cost about $26 to $52 more and would come to Troy first.
- **The S4 figures** come from medians of exams at older hashes; the real cost may differ, and the guard and the high figure bound it.
- **`affected` on the $0 steps.** This plan expects no case, from reading `brief.py`, the cases, and the case projects' templates. The tool decides on each step's commit. A step that must change a template the cases lack (section 3) would run every case, or first need the exam to leave out templates that no role reads, a harness change whose proof of the anchors cost $11.11 to $12.40 in the last three such proofs.
- **The issues' size.** R25, R29, and R30 each touch ten or more files; a step may split into two PRs if R03-like review size demands it, with no change in its exam.
- **The model fix in C/C++**, a patched and rebuilt copy, has never run; recipe-menu is a Python project.
- **The first real use** of every step is recipe-menu's v0.3; until then each is checked by tests and, for S4, by the role exam.

## 9. Decisions for Troy

Troy approved every decision on 2026-11-30 with the recommendation ("全按推荐").

| ID | Question | Options | Recommended and approved |
| --- | --- | --- | --- |
| D296 | Does proposal 7, the model fix, become part of F17's step 3, and does TE2 get the test-behavior card? | A: no: the model fix is S6 as Troy approved it in tstack #148, a patch that CI applies, whose words reach no case; TE2's card waits for a TE2 case (F17 D170). B: A, and the card for TE2 now, with a TE2 case built first from #151's round 1, about $72 to $118 more. C: the model fix inside S4. | A. Under #148 the model fix is a Hard check of each bug's test PR, not a card, so it needs no exam, and in S4 it would only wait on S4's exam and its stop rule. B pays for a TE2 case before the card has shown, in S4, that it moves the Test Engineer at all. |
| D297 | Where do the rules' words for roles live? | A: in brief sentences for the task and context each one serves, as F17's card table does; no agent file and not `common.md` changes. Six cases run: $187.20 to $374.40 with the card. B: in the agent files that the issues list: the Architect's, the Code Reviewer's, the Test Manager's, the Test Engineer's, and the Interface Designer's, so ten cases run: $387.80 to $775.60 with the card. | A. Troy approved the same reason for F17 (D162): a role reads the words where it needs them, and only the cases of those tasks run. Most of the new words are for a bug, a test fix, or a release, which no case covers, so in an agent file they would run cases they cannot change, such as tm-plan-expected at about $125 a round. |
| D298 | Do F17's card and R25's words for the reviewers share one PR? | A: yes, S4, so tm-test-review runs once; a card that misses its target is reverted, and R25's words stay when the other cases are not worse. B: two PRs, the card first: tm-test-review runs twice, $26.10 to $52.20 more, and each change is measured alone. | A. Troy asked for each role's cases to run once. The two changes touch different parts of TM2's brief, and only tm-test-review sees both. |
| D299 | Which IDs do the seven rules get? | A: R25 to R31 in issue order, fixed now: #146 R25, #147 R26, #148 R27, #149 R28, #150 R29, #151 R30, #152 R31. B: the next free ID as each rule merges. C: one ID for all seven, with lettered parts. | A. The IDs are known before the build, so each PR, test, and cross-reference, such as R16's mention of R28, is written once. B makes an ID depend on the order of merges. C breaks the table's one rule per row. |
| D300 | Who approves a `[docs] Change the architecture for <ID>` PR? (tstack #145 fault 2) | A: Troy, as its own PR (W2), in place of the escalation message before it, in the requirement change flow too; `status` gives `merged_by: troy` for a feature or a bug, and keeps `f07` for a P rule's, which Troy approved in the rule's proposal (F09 D82). B: Troy for a bug's plan PR, as R30 says, but the requirement change flow keeps its escalation (W6) and troy-mode merges its PR. C: both, the escalation and then the PR, as on #144 and #146. | A. R30 already makes a bug's PR Troy's one decision; A gives a requirement change the same single wait on the written ADR and its summary, which R22 checks. recipe-menu treated both bugs' architecture PRs as Troy's (W2 on #135 and #146). C is two waits for one decision. |
| D301 | How does a wait end when Troy answers in chat? (tstack #145 fault 1) | A: the main session posts `Answer from Troy: <trigger>` with Troy's words where the escalation was posted, and a carried wait that names a PR no longer open is dropped. B: `status --answered` clears the wait on this PC, with no comment. C: only the merged PR's fix; an answered escalation waits for the next heading, as today. | A. The answer is then on GitHub for any session, and the retrospective's wait hours end at it. B leaves no record outside one PC's progress file. C leaves the W6 case of #144 as it was. |
| D302 | How does AR6 brief several rules for every project from one retrospective? (tstack #145 fault 3) | A: provisional R IDs: AR6 takes any R ID from the next free one on, and its brief says the ID is provisional. B: an item that names the proposal, such as `retro-v0.2.0-2`. C: one AR6 run for all of a retrospective's proposals. | A. It keeps the item's grammar and gives each brief and issue its own ID; the issue's title names the proposal, and tstack gives the real ID, as D299 does now. B adds a new kind of item to `brief`. C mixes unrelated proposals in one report, against F09's one rule at a time. |
| D303 | How does the batch land and get checked? | A: ten steps in the order of section 5.1, S2 to S8 one at a time and S10 beside them, each PR with one commit, tests written first by a separate agent from the issue and this plan, and planted bugs; no trial; Troy's one yes covers $217.20 to $424.40, and S1 goes first under the standing yes. B: one PR per issue, with R25 in one PR: tm-test-review runs twice, $26.10 to $52.20 more. C: A, with trials on `ZJUCao/troy-mode-trial` for S5 and S6, about $35 to $50 more. | A. Only S4 reaches cases, and each of its six runs once; every other step is checked by tests, and their first real use is recipe-menu's v0.3. C's trials would show the bug path and the model fix on a sample project first, at the cost of role runs that the tests and the exam do not need. |

## 10. Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-11-30 | First draft, with D296 to D303, the requirement text proposals P1 to P8, and the budget, for Troy. It builds tstack #146 to #152 as Troy approved them on 2026-11-29. |
| 1.0 | 2026-11-30 | Approved by Troy ("全按推荐"): D296 to D303 with every recommended answer, P1 to P8 as written, and the budget of $217.20 to $424.40. Requirements 1.74 records the decisions, and F17 design 1.3 points at this plan. |
| 1.1 | 2026-11-30 | S1's status in section 5.1: built in tstack PR #154 (plugin 0.21.1), written and checked by tests, $0 spent, and not yet used on a real project. Requirements 1.75 records F07's status and P8's clause for D301. |
| 1.2 | 2026-12-01 | S2's status in section 5.1: built in tstack PR #156 (plugin 0.22.0), written and checked by tests, $0 spent, no exam case affected, and not yet used on a real project. Requirements 1.76 adds R26's row (P1), and 1.77 P6's text, P8's clause for R26, and F07's status. |
| 1.3 | 2026-12-01 | S3's status in section 5.1: built in tstack PR #158 (plugin 0.23.0), written and checked by tests in the engine and the skill, $0 spent, no exam case affected; reviewers do not write the block until S4, and it is not yet used on a real project. Requirements 1.78 adds P5's sentence for R25, P8's clause for follow-ups, and F07's status. |
| 1.4 | 2026-12-06 | S4's status in section 5.1: built in tstack PR #160 (plugin 0.24.0), written and checked by tests and by role exam 2026-12-01-2 (te-plan-asserts from 3 of 5 to 5 of 5 and tm-test-review from 4 of 5 to 5 of 5, the four Architect and Code Reviewer cases not worse), $273.79 spent, and not yet used on a real project. Requirements 1.79 adds R25's row (P1) and F17's P3 row, and 1.80 P4's paragraph "Follow-ups", P8's clause for D297, and the statuses of F07 and F17. |
| 1.5 | 2026-12-06 | S5's status in section 5.1: built in tstack PR #162 (plugin 0.25.0), written and checked by tests, $0 spent, no exam case affected, and not yet used on a real project. Requirements 1.81 adds the rows of R30 and R31 (P1), and 1.82 P2's item 2, P3's paragraph for R30, P4's change to "Disputed tests", P7, P8's clauses for R30, R31, D300, and D302, and F07's status. |
| 1.6 | 2026-12-06 | S6's status in section 5.1: built in tstack PR #164 (plugin 0.26.0), written and checked by tests, $0 spent, no exam case affected, and not yet used on a real project. The model fix ran on the bug PRs of the Python and C/C++ sample projects in tstack's CI, so the C/C++ model fix of section 8 has now run on a sample. Requirements 1.83 adds R27's row (P1), and 1.84 P3's sentence for R27, P8's clauses for R27 in F02 and F03, and the statuses of F02, F03, and F07. |
| 1.7 | 2026-12-07 | S7's status in section 5.1: built in tstack PR #166 (plugin 0.27.0), written and checked by tests, $0 spent, no exam case affected, and not yet used on a real project. Requirements 1.85 adds R28's row and R16's Enforced by (P1), and 1.86 P5's item for R28 in 5.5, P8's clauses for R28 in F02, F03, and F08, and the statuses of F02, F03, F07, and F08. Troy chose on 2026-12-07 that P5's new item is item 3 and the items after it become 4 to 7, so sections 4.9 and 6 name the retrospective item 7, and P5's sentence for R29 goes into item 4, the release test. |
| 1.8 | 2026-12-09 | S8's status in section 5.1: built in tstack PR #168 (plugin 0.28.0), written and checked by tests, $0 spent, no exam case affected, and not yet used on a real project. Requirements 1.87 adds R29's row (P1), and 1.88 P2's sentence for R29 in 3.3, P5's sentence for R29 in 5.5, P8's clauses for R29 in F08 and F15, and the statuses of F07, F08, and F15. |
| 1.9 | 2026-12-09 | S9's status in section 5.1: built in tstack PR #170 (plugin 0.29.0), written and checked by tests and planted bugs, no exam case affected; its replay of recipe-menu v0.1's records found 2 of the four lessons #94 missed, $12.86 spent; not yet used on a real project. S10's status: the `interrogate` replay failed, $21.07 spent, and `interrogate` is dropped (F17 D170). The batch spent $307.72 in all, $273.79 (S4) + $12.86 (S9) + $21.07 (S10), within Troy's $217.20 to $424.40. Requirements 1.89 lands F17's P3 row for `reflect` and its P5 sentence, and 1.90 F17's status. |
