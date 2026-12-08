---
troy-doc: "rules"
lang: "en"
version: "1.0"
updated: "{{init-date}}"
status: "Seeded by troy-init from troy-mode."
mirror: "rules.zh-CN.md"
---

# {{project-name}} rules

<!-- template: troy-init fills in {{project-name}} and {{init-date}}. Rules R01 to R31 come from troy-mode. This project's own rules are added below them as P01, P02, and so on, through the rule change flow (troy-mode requirements 5.8). Write None for a section, field, or table that has nothing to hold. Remove every template comment and every {{marker}} before the document merges. -->

## 1. Rule types

- **Hard** blocks the merge.
- **Soft** allows the PR when its description gives a reason.
- **Review** is checked by a role.
- **Process** is followed by troy-mode itself.

## 2. Rules

| ID | Rule | Type | Enforced by | Scope | Since |
| --- | --- | --- | --- | --- | --- |
| R01 | Each PR has exactly one commit, and its subject line equals the PR title. Review fixes amend that commit, or the PR is squash-merged. | Hard | CI | troy-mode | {{init-date}} |
| R02 | Each PR holds one stage's output only: documents, source, or tests. | Hard | CI | troy-mode | {{init-date}} |
| R03 | A source PR changes at most 500 lines (added plus deleted, not counting lock files or generated files) in at most 5 files. Test PRs have no limit. A PR that only splits a file may pass the limit and says so. | Soft | CI | troy-mode | {{init-date}} |
| R04 | A function body has at most 50 lines, not counting comments, doc comments, or blank lines. A complex external interface calls single-purpose internal functions. | Hard | Lint | troy-mode | {{init-date}} |
| R05 | Doc comments follow Google style. Code comments are in English only. | Hard | Lint | troy-mode | {{init-date}} |
| R06 | A source file has at most 500 lines in total, comments included. Larger files are split. | Soft | Lint | troy-mode | {{init-date}} |
| R07 | Modules depend on each other only in the directions the architecture allows, only through external interfaces, and never in a cycle. | Hard | Dependency checker | troy-mode | {{init-date}} |
| R08 | The Developer never edits test files. | Hard | Hook and CI | troy-mode | {{init-date}} |
| R09 | Every new test in a test PR fails against the mock. | Hard | CI | troy-mode | {{init-date}} |
| R10 | Every test is tagged with its case ID or bug ID: the test's own name starts with it, for example `test_f04_t07_writes_header`. Tests of features not yet accepted and of bugs not yet fixed count as expected failures. Every other test must pass. | Hard | Test runner config and CI | troy-mode | {{init-date}} |
| R11 | In an implementation PR, the changed code has at least 90% line coverage and 80% branch coverage. 95% is a target, not a gate. An excluded line needs a written reason and the Test Manager's approval. | Hard | CI | troy-mode | {{init-date}} |
| R12 | English documents are the source of truth. A PR that changes an English document also updates its Chinese mirror. The mirror's header names the English version it matches. | Hard | CI | troy-mode | {{init-date}} |
| R13 | A status label says how far a feature really goes, for example "passes tests on main" versus "usable on Troy's devices". | Review | Product Manager | troy-mode | {{init-date}} |
| R14 | Only interfaces with a performance target get performance tests. They run on a fixed machine, with a margin, against the previous baseline. | Review | Test Manager | troy-mode | {{init-date}} |
| R15 | Every fixed bug keeps its reproduction test. | Review | Test Manager | troy-mode | {{init-date}} |
| R16 | A new third-party dependency needs the Architect's approval. | Review | Architect. CI flags every change to dependency files, except a `[version]` PR's change of the version line (R28). | troy-mode | {{init-date}} |
| R17 | At 3 review rounds without agreement, the Architect, or the Product Manager when the loop is the Architect's own review, rules and records the reason in the PR. Troy can overturn the ruling. | Process | troy-mode | troy-mode | {{init-date}} |
| R18 | Troy approves PR 1 and PR 2 of the first features, in chat or by merging them. After an approval in chat, Claude merges them. Claude merges every other PR once its checks and reviews pass. Troy decides when Claude merges everything. With spot checks on, Claude also merges PR 1 and PR 2 of later features, except a risky one. | Process | troy-mode | troy-mode | {{init-date}} |
| R19 | Commits use the email in Troy's global CLAUDE.md. Commit messages, PR titles and descriptions, PR comments and reviews, issues, and release notes carry no Claude attribution and do not mention Claude or Anthropic at all, unless `.troy-mode/config.toml` sets the attribution mode to `trailers`. Text for GitHub is checked before it is posted, because GitHub keeps the history of every edit. | Hard | Hook and CI. Only the hook checks comments, reviews, issues, and release notes, before they are posted. | troy-mode | {{init-date}} |
| R20 | A merged document or PR description holds no template markers or template guidance. | Hard | CI | troy-mode | {{init-date}} |
| R21 | Every change reaches `main` through a PR from its own branch. Never commit on `main`, push `main`, or open a PR from `main`. | Hard | Hook, and a branch rule on `main` that troy-init adds where GitHub allows it (a public repository, or a paid plan): changes only through PRs, no force pushes, no deletion | troy-mode | {{init-date}} |
| R22 | The description of every interface design, test plan, requirements, and architecture PR opens with a summary for Troy, in Chinese and then English: what changes for Troy, each point Troy decides with a recommendation, and the risks. Each language has at most 2,000 characters (`[summary] max_chars` in `.troy-mode/config.toml`) and holds no internal IDs. | Hard | CI | troy-mode | {{init-date}} |
| R23 | In a command that troy-mode runs, Python never reads its program from standard input: no `python -`, no `python -i`, and no `python` without a script, `-c`, or `-m`, whatever feeds standard input (a heredoc, a pipe, `/dev/null`, or nothing). Such a run can hang at Python's interactive prompt. Write the script to a file in the scratchpad and run that file with the project's Python. | Hard | Hook (refuses the command before it starts) | troy-mode | {{init-date}} |
| R24 | A PR merges only when its branch holds the latest `origin/main` and its checks passed on that head commit. When `main` has moved since the push, troy-mode rebases, pushes, and waits for the checks again, so two PRs that pass alone never break `main` together. | Process | troy-mode | troy-mode | {{init-date}} |
| R25 | A review lists the work that it leaves to a later PR under `Outside this PR:`, apart from its findings: one line each, with the change, the file and line or the section, and the role that makes it. Each line is a follow-up. troy-mode keeps it open from that comment until a merged PR names it on the `Follow-ups:` line of its description, a note for a later feature takes it over, or troy-mode drops it with a reason. `status`, the progress file, and the retrospective list every open follow-up. | Process | troy-mode: the reviewers' report field and the engine that reads it | troy-mode | {{init-date}} |
| R26 | When the last full test run took more than 100 seconds, by the time in `reports/junit.xml`, the brief of a role that runs code checks names only the PR's tests: the tests whose names start with the PR's feature or bug ID, and the test files the PR changes. The brief says that the main session runs the full suite, coverage, and `troy-check code`. A role's command that runs past two minutes moves to the background, and the role reports without its result. When no full run's time exists, the brief names the full suite. | Process | troy-mode: the engine's brief | troy-mode | {{init-date}} |
| R27 | A bug's test PR (`[B<n> A/B test]`) carries a model fix in its description: one patch that fixes the bug as the design and the Test Manager's triage say, and changes only files that a fix PR may change. With the patch applied, every test of the bug passes, and every other test that must pass still passes. The model fix never merges: the Developer writes the fix in PR B. | Hard | CI; the Test Manager and the Code Reviewer review the patch | troy-mode | {{init-date}} |
| R28 | Each release, a patch release too, first raises the project's version to the release's tag in one PR titled `[version] Raise the version to <tag>`, before the version tests and the release PR. That PR changes only the version, in every file that holds it: the language pack's build file and each file in `[version] files` of `.troy-mode/config.toml`. No other PR changes the version, and a release PR merges only when each of those files holds its tag's version. | Hard | CI; troy-mode's release steps open the `[version]` PR | troy-mode | {{init-date}} |
| R29 | Troy can accept a version without running some or all of Troy's device-test scenarios. The acceptance record then names each scenario not run, and the version's features keep their status labels, because nobody used the version on Troy's devices (R13). They become "Usable on Troy's devices" only after a later device test passes every scenario not run. | Process | troy-mode: `accept-version` records the scenarios not run and sets the statuses | troy-mode | {{init-date}} |
| R30 | When a bug's fix needs an approved architecture, ADR, interface design, or test plan to change, such as a security finding against a risk Troy accepted, the Architect plans every document and test change in one run, and one `[docs]` PR holds all the document changes, ahead of PR A. Troy decides once, on that PR, when it changes the architecture or a point Troy decided. PR A then holds the reproduction test with the changes to existing tests, and PR B the fix. | Process | troy-mode: the engine keeps the order | troy-mode | {{init-date}} |
| R31 | When a role finds a test wrong after its feature's tests have merged, the Test Manager rules on it before the test or the code changes, at stage 5, at stage 6, or after acceptance; the Product Manager never decides it. A wrong test is fixed in the feature's test-fix PR, whose description opens with the ruling. Wrong code goes back to the Developer before the implementation merges, and to the bug flow after it has merged. | Process | troy-mode | troy-mode | {{init-date}} |

<!-- template: troy-mode's rule change flow adds this project's own rules here, after the R rows, one row each, with the next free ID (P01, P02, and so on) and Scope "project". Example row: | P01 | {{rule}} | {{type}} | {{enforced-by}} | project | {{YYYY-MM-DD}} |. A retired rule keeps its row: its Rule cell starts with "Retired on <date>.", its Enforced by cell says None, and its ID is never used again. When existing code breaks a new check, the tool's config exempts each violating file on one line with the comment baseline: P01, until a cleanup PR fixes the file and deletes the line. -->

## 3. Change log

| Version | Date | Change |
| --- | --- | --- |
| 1.0 | {{init-date}} | Seeded with R01 to R31 from troy-mode. |
