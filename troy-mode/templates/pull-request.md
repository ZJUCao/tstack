<!--
template: PR title is [<ID> <stage>] <summary>, or [<kind>] <summary> for a PR that belongs to no feature or bug.
  [F04 1/6 design]     documents
  [F04 2/6 test-plan]  documents
  [F04 3/6 mock]       source
  [F04 4/6 tests]      tests
  [F04 5/6 impl]       source
  [F04 6/6 accept]     documents
  [B12 A/B test]       tests
  [B12 B/B fix]        source
  [F04 test-fix]       tests
  [docs]               documents
  [rules]              rules table and check config
  [refactor]           source
  [version]            the version line of every version file, raised to the release's tag (R28)
Each PR has exactly one commit (R01) and holds one stage's output only (R02).
A design, test plan, requirements, or architecture PR starts with the author's summary for Troy, from .troy-mode/templates/summary-for-troy.md, before Why (R22). Other PRs start with Why.
A PR that does follow-ups names them on the Follow-ups line of Why, such as "Follow-ups: #105.1, #99.2"; its merge closes them (R25). A PR that does none drops the line.
A bug's test PR ([B12 A/B test]) carries its model fix under Model fix: the Test Engineer's reports/model-fix.patch in one ```diff block, refreshed each round; CI applies it and runs the tests again (R27). Other PRs drop the section.
Remove this comment and every {{marker}} before opening the PR.
-->

## Why

{{goal, in one or two sentences}}

Follow-ups: {{the follow-ups this PR does, such as #105.1, #99.2}}

## What

{{the change, with the IDs it covers}}

## Checks

{{what ran and the result}}

## Model fix

{{a bug's test PR only: reports/model-fix.patch in one diff block}}

## Soft-limit reason

{{why this PR passes R03 or R06, or None}}
