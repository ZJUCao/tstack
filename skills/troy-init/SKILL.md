---
name: troy-init
description: Make this folder a troy-mode project, add its language pack, or bring troy-mode's files in it up to date. Runs troy-init's engine and takes its result through one [rules] PR, which it merges once the checks pass. Use only when Troy types /tstack:troy-init.
disable-model-invocation: true
---

# troy-init

troy-init turns a folder into a troy-mode project and keeps troy-mode's files in it current. tstack's F06 design (`docs/troy-mode/design/F06-troy-init.md`) is the source for every step below. Talk to Troy in Troy's language.

| Troy types | Step | Engine command |
| --- | --- | --- |
| `/tstack:troy-init` | Setup | `setup --email <address>` |
| `/tstack:troy-init lang python` or `lang cpp` | Language step | `lang python` or `lang cpp` |
| `/tstack:troy-init upgrade` | Upgrade | `upgrade` |

## The engine

The engine is `${CLAUDE_PLUGIN_ROOT}/troy-mode/init/troy_init.py`. Run it from the project's root with Python 3.11 or newer: `$TROY_MODE_PYTHON` when that is set, else `python` on Windows and `python3` elsewhere, as troy-mode's skill runs its engines. It uses the standard library only.

- It changes files and the repository's git config only. It never commits, pushes, or calls GitHub. You do those, in the PR flow below.
- `--dry-run --json` checks and plans without changing anything. The JSON report lists each path with its action, the `conflicts` and `problems` that stop the step, the exact paths to `stage`, the `executable` paths among them, the `email` check, and `next_steps`.
- Exit code 0: done, or a dry run found nothing in the way. 1: stopped before changing anything; the report says why. 2: the engine could not run; show Troy its error.
- `--replace <path>` lets the engine overwrite one file it did not write. Pass it only for files Troy said yes to.
- `--email` is the commit email in Troy's global CLAUDE.md (`~/.claude/CLAUDE.md`), for example `148482542+ZJUCao@users.noreply.github.com`. If it names none, ask Troy.

## Before the engine runs

1. Run the step's engine command with `--dry-run --json`. If the folder is not a git repository yet, run `git init -b main` first; nobody commits on `main` locally (R21). Every step stops on `main`, so for the language step and upgrade, create the step's branch first (PR flow step 2) and run the dry run there. At setup in a folder without `origin`, the dry run's problems name the missing `origin` and the branch `main`; PR flow steps 1 and 2 clear them.
2. Collect everything that has no clear default and ask Troy in one message:
   - Setup with no `origin` remote: whether to create the private GitHub repository `<owner>/<project>`, with the owner from `gh api user --jq .login` and the project name from the folder, and with R21's branch rule on `main` where Troy's GitHub plan allows it: changes only through PRs, no force push or deletion, and `troy-mode checks` must pass (section "R21's branch rule"). Creating it is the only step that reaches outside the project, so always ask.
   - Setup with an `origin` remote, or upgrade: first run items 1 and 2 of section "R21's branch rule". When `add` is not empty, ask whether to add those rulesets to `main` of `<owner>/<project>`, say what each does, and list the repository's rulesets in `existing`, which stay as they are.
   - Each path in `conflicts`: whether troy-init may replace it. A file Troy keeps stops the step, so say what that means.
   - Language step: which series the project belongs to, if any (the environment's name and the folders of the other members).
3. If the folder already has commits but no `origin`, stop and ask Troy how to publish them. R21 forbids pushing `main`.

Upgrade: when the dry run says `changed` is false, tell Troy there is nothing to upgrade, run `git switch --detach origin/main`, delete the branch, and stop. Open no PR. R21's branch rule still runs: add what Troy said yes to, as items 4 and 5 of section "R21's branch rule" say.

## The PR flow

Each step lands as one `[rules]` PR with one commit (design section 7). F07 runs the same steps when it runs the engine itself.

1. **Repository and branch rule.** If the folder has no `origin` and Troy said yes: `gh repo create <owner>/<project> --private --add-readme`, then `git remote add origin <url>` and `git fetch origin`. Take the URL for the git protocol gh uses (`gh config get git_protocol -h github.com`): `git@github.com:<owner>/<project>.git` for ssh, `https://github.com/<owner>/<project>.git` for https. GitHub makes the first commit on `main`. Then run section "R21's branch rule" from item 1; Troy's yes to the repository covers it. For a repository that already had `origin`, run its items 4 and 5 when Troy said yes. At the language step, skip this.
2. **Branch.** `git switch -c troy-mode/init origin/main` for setup, `troy-mode/lang-<name>` for the language step, or `troy-mode/upgrade-<version>` for upgrade.
3. **Engine.** Run the step without `--dry-run`, with `--json` and the `--replace` paths Troy approved. If the report's `email` says the address does not match, set it in this repository: `git config user.email <address>`.
4. **Stage.** `git add -- <path>` for exactly the paths in `stage`, then `git add --chmod=+x -- <path>` for those in `executable` (the git hooks; a Windows checkout does not record the executable bit). Never `git add -A` or `git add .`: files that were there before the step stay out of its PR.
5. **Commit.** One commit whose subject is the PR title (R01): `[rules] Set up troy-mode`, `[rules] Add the Python pack`, `[rules] Add the C/C++ pack`, or `[rules] Upgrade troy-mode to <version>`. No attribution: no `Co-Authored-By` line, no "Generated with" line, and no mention of Claude or Anthropic in the commit, the PR title, or the PR description (R19). The git hooks check this when they are on.
6. **Check.** Write the PR description from `.github/pull_request_template.md`: Why, What, Checks, and Soft-limit reason "None", with the template comment removed. Run `python .troy-mode/checks/troy_check.py pr --base origin/main --title "<title>" --body-file <file>`. Stop on any `fail`. At setup, R19 warns that commit emails are not checked, because `origin/main` has no config yet; that is expected.
7. **PR.** `git push -u origin <branch>`. Then, as its own command, `gh pr create --base main --head <branch> --title "<title>" --body-file <file>`.
8. **Merge.** Wait for the checks once with `gh pr checks <number> --watch`. When all pass, run `git switch --detach`, then merge with `gh pr merge <number> --rebase --delete-branch --match-head-commit <sha>`, where `<sha>` is the full commit ID you pushed (R18 lets Claude merge every PR except PR 1 and PR 2 of the first features). Detaching first keeps `gh` from checking out `main` before it deletes the branch; in a worktree, `main` is often checked out elsewhere, and git refuses to check it out twice. When a check fails, stop and report it. Then `git fetch origin`, and record the step in `.troy-mode/progress.md`.

## R21's branch rule

R21 says every change reaches `main` through a PR. Where Troy's GitHub plan allows it, troy-init puts two rulesets on `main` that GitHub enforces: `R21: main only through PRs` (no deletion, no force push, changes only through PRs with no approval needed) and `troy-mode checks must pass` (the `troy-mode checks` job is required). tstack's F06 design, section 4.7, is the source. This runs at setup and at upgrade, before the step's PR, and never at the language step. Save GitHub's answers to files in the git dir (`git rev-parse --git-dir`), through Bash, for example `<git dir>/troy-mode/rules-main.json`.

1. **Probe.** `gh api repos/<owner>/<project>/branches/main/protection`. A 403 whose message names the plan ("Upgrade to GitHub Pro or make this repository public") means GitHub's plan has no branch rules for this private repository: say that R21's branch rule cannot be added, so R21 rests on the local git hooks and `troy-mode checks` stays optional, ask nothing about it, and skip the rest. A 404 ("Branch not protected") or a 200 means the plan allows it. On any other answer, report GitHub's message and go on without the rule.
2. **Read.** `gh api repos/<owner>/<project>/rules/branches/main` and `gh api repos/<owner>/<project>/rulesets`, each saved to its own file, then the engine's `branch-rule --rules <rules file> --rulesets <rulesets file> --json`. It reports `r21` and `checks` (whether each is in force on `main`), `existing` (the repository's rulesets), `add` (each ruleset to add, with the absolute path of its body), and `held` (a missing ruleset whose name a ruleset of the repository already has). When `add` is empty, the rule is already on: say so, name any `held` ruleset for Troy, and skip the rest. When a read fails, report GitHub's message and go on without the rule.
3. **Ask.** Troy's yes comes from the one message of "Before the engine runs". On no, go on without the rule.
4. **Add.** For each entry of `add`, in order: `gh api -X POST repos/<owner>/<project>/rulesets --input <body>`, with `<body>` the absolute path from `add`, so that the hooks can read the body before the call. A 403 that names the plan: say what item 1 says. On any other error, report GitHub's message and go on without the rule.
5. **Check.** Read the rules again as in item 2, and report the rule as on only when `add` is now empty. When GitHub took a ruleset that is not in force, report that with the ruleset's link and leave it to Troy.

The repository's other rulesets stay as they are: never change, turn on, or delete a ruleset, never add a bypass actor, and never use classic branch protection. GitHub applies every active ruleset together, so a stricter one that is already there still holds. If a permission refuses a call, for example when auto mode denies the POST, stop and ask Troy; never work around it with another call or GitHub's settings page.

## After setup merges

- **Git hooks.** When the report's `hooks_path` is set, the git hooks are on in this clone. In other clones, tstack's `SessionStart` hook turns them on. When it is null, this tstack has no git hooks yet.
- **Next.** The requirements (Product Manager), or the architecture (Architect) when `docs/requirements.md` already exists.

## Language step

The language step adds the language pack (tstack's F03) and its CI job, after Troy approved the architecture: `docs/architecture.md` on `origin/main` must have `version` 1.0 or higher. The engine checks this and stops otherwise.

- **Engine command.** `lang python` or `lang cpp`, with these options:
  - `--environment <name>`, and one `--series <folder>` for each other member, when Troy says the project belongs to a series, for example `--environment troy-agent-env --series ../troy-voice`. With no series, leave both out: the environment is named after the project.
  - `--mamba <path>` when `mamba` is not on the PATH and `$MAMBA_EXE` is not set, for example Miniforge's `Library\bin\mamba.exe` on Windows. mamba then also needs `MAMBA_ROOT_PREFIX` set to the Miniforge folder.
  - `--env-prefix <folder>` only when Troy wants the environment in a folder rather than a named one. Trials use it, so they leave no named environment behind.
  - `--package <name>` (Python only) when the package under `src/` should not be the project name in snake case.
  - `--project-name <name>` when the name in a new `pyproject.toml` or `CMakeLists.txt` should not be the folder's name.
- **Dry run.** Its `environment` entry says whether the environment exists and lists the mamba commands the step will run: create it when missing, compile the lock with the environment's uv from every member's manifest, and install the lock. Creating an environment downloads Python and the tools and takes a few minutes. Its `legacy` entry lists existing tests that go into `[tests] legacy`, so R10 does not fail their names; tell Troy which.
- **Stops.** The step stops when `pyproject.toml` already holds one of the pack's tables, or `CMakeLists.txt` does not include `cmake/troy.cmake`; the report's `problems` say what to change. Ask Troy before you change the project's own build file.
- **If mamba or uv fails,** the engine exits 2 and has put the project's files back. Show Troy the error. An environment it created stays.
- **PR flow.** As below, with the branch `git switch -c troy-mode/lang-python origin/main` (or `troy-mode/lang-cpp`) and the title `[rules] Add the Python pack` or `[rules] Add the C/C++ pack`. troy-check's R16 warns that dependency files changed; the pack's own tools need no further approval. Until the first mock PR, the pack's CI job finds no code, skips its code steps, and passes with "No code yet" in its summary.
- **After it merges.** The setup steps that need code, `uv pip install -e . --no-deps` (Python) and `cmake --preset coverage` (C/C++), wait for the first mock: F07 puts them into DV1's brief. Other members of a series get the new lock in their own PRs.

## Upgrade

Upgrade replaces troy-mode's own files (troy-check, the templates, the PR template, the workflow) when nobody edited them since troy-init wrote them, creates the files tstack added, and deletes the ones it dropped. An edited file is a conflict: ask Troy whether to replace it. It brings the R rows of `docs/rules.md` and its mirror up to date and keeps the P rows. It never changes `.troy-mode/config.toml` or the build files, with one exception: the one comment line in each of `.troy-mode/config.toml` and `pyproject.toml` that named the plugin before tstack is rewritten when it is exactly what troy-init wrote (F19 design section 8). Show Troy the report's `differences`, which Troy may take into a rules PR.

## Report

Tell Troy, in Troy's language, what the step did and what it did not do, for example:

```text
Setup is done.
  PR #1 "[rules] Set up troy-mode": troy-check passed (R01, R02, R12, R19, R20), merged.
  R21's branch rule is on main: changes only through PRs, and troy-mode checks must pass.
  Git hooks are on.
  Next: the requirements (Product Manager).
```
