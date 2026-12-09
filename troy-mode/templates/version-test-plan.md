---
troy-doc: "{{version}}-test-plan"
lang: "en"
version: "0.1"
updated: "{{YYYY-MM-DD}}"
status: "Draft."
mirror: "test-plan.zh-CN.md"
---

# {{version}} version test plan

<!-- template: The Test Manager writes this when the version is planned, not at the end. Write None for a section, field, or table that has nothing to hold. Remove every template comment and every {{marker}} before the document merges. -->

## 1. Version

- Version: {{version}}
- Features: {{feature-ids}}
- Requirements: [docs/requirements.md](../../requirements.md#6-version-plan)

## 2. End-to-end scenarios

<!-- template: Take each scenario from the user flows in the requirements. IDs are {{version}}-S01, {{version}}-S02, and so on. Run by says who runs the scenario: Claude, as an automated version test that the Test Engineer writes in version-tests/ and that runs only on Troy's PC at release, or Troy, by hand on a device that only Troy has, such as a phone. -->

| ID | Scenario | Run by | Steps | Expected result |
| --- | --- | --- | --- | --- |
| {{version}}-S01 | {{scenario}} | {{Claude or Troy}} | {{steps}} | {{expected-result}} |

## 3. Performance and stress cases

<!-- template: Stress tests need the whole system, so they live here and not in feature test plans. Continue the scenario numbering. Take each case from a performance target in the requirements. -->

| ID | Target | Load | Duration | Machine | Run by |
| --- | --- | --- | --- | --- | --- |
| {{version}}-S{{nn}} | PT{{nn}} | {{load}} | {{duration}} | {{machine}} | {{Claude or Troy}} |

## 4. Devices

| Device | Operating system | Run by |
| --- | --- | --- |
| {{device}} | {{operating-system}} | {{Troy or Claude}} |

## 5. Acceptance record

<!-- template: troy-mode's accept-version adds a row here when Troy accepts the version. Its Result names each of Troy's scenarios that Troy did not run, in the form "Accepted as v0.2.0; not run: v0.2-S17, v0.2-S18", and a later device test that Troy asks for adds a row such as "Device test of v0.2.0: ran v0.2-S17, v0.2-S18" (R29). The version's features become "Usable on Troy's devices" only when no scenario is left unrun. -->

| Date | Result | Troy's notes |
| --- | --- | --- |
| {{YYYY-MM-DD}} | {{Accepted or Not accepted}} | {{notes}} |

## 6. Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | {{YYYY-MM-DD}} | First draft. |
