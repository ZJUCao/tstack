"""Skill group (F06 design 2, 3.1, 4.7, 7, and 8): troy-init's SKILL.md and the entry skill's.

skills/troy-init/SKILL.md runs the engine and the PR flow, and adds R21's
branch rule and the check's ruleset on GitHub (design 4.7). The entry skill,
skills/troy-mode/SKILL.md, names the branch rule in its project setup and
upgrade (design 8).
"""

import re
import unittest

from init_helpers import PLUGIN_ROOT

SKILL = PLUGIN_ROOT / "skills/troy-init/SKILL.md"
ENTRY_SKILL = PLUGIN_ROOT / "skills/troy-mode/SKILL.md"
NAMED_TEXTS = (
    "${CLAUDE_PLUGIN_ROOT}/troy-mode/init/troy_init.py",
    "--dry-run --json",
    "git init -b main",
    "gh repo create",
    "--private",
    "git switch -c troy-mode/init origin/main",
    "--chmod=+x",
    "[rules] Set up troy-mode",
    "[rules] Upgrade troy-mode to <version>",
    "troy_check.py pr",
    "gh pr create --base main",
    "gh pr checks <number> --watch",
    "gh pr merge <number> --rebase --delete-branch --match-head-commit",
    "git switch --detach",
    "git fetch origin",
)
# Step 8 of the PR flow no longer checks out main (F07 design 12), so troy-init
# also works in a worktree whose main is checked out elsewhere.
GONE_TEXTS = ("git pull --ff-only", "git switch main")
# R21's branch rule and the check's ruleset (design 4.7, D291 to D293).
BRANCH_RULE_TEXTS = (
    "branches/main/protection",
    "rules/branches/main",
    "gh api -X POST repos/<owner>/<project>/rulesets --input",
    "troy-mode checks must pass",
)
# The classic branch protection step that marked the check required after setup.
GONE_REQUIRED_CHECK_TEXTS = (
    "**Required check.**",
    "mark `troy-mode checks` as a required status check",
)
PLAN_403 = "Upgrade to GitHub Pro"
POST = "gh api -X POST"
RULE_WORDS = re.compile(r"R21|branch rule|ruleset", re.I)
LANGUAGE_STEP_TEXTS = (
    "lang python",
    "lang cpp",
    "--env-prefix",
    "--series",
    "troy-mode/lang-",
    "[rules] Add the Python pack",
    "[rules] Add the C/C++ pack",
)


def section(body: str, heading: str) -> str:
    """The text under a level-two heading, up to the next level-two heading."""
    lines = body.split("\n")
    if heading not in lines:
        return ""
    start = lines.index(heading) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[start:end])


def paragraphs(body: str) -> list:
    """The blocks of text between blank lines."""
    return [block for block in re.split(r"\n\s*\n", body) if block.strip()]


def sentences(body: str) -> list:
    """The body split after each full stop, question mark, exclamation mark, or colon."""
    return re.split(r"(?<=[.!?:])\s+", body)


def read_skill(path) -> str:
    """A SKILL.md's text with CRLF made LF, or "" when it is missing."""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n") if path.is_file() else ""


def split_skill(text: str) -> tuple:
    """Splits SKILL.md into its front matter fields and the text after it."""
    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0] != "---":
        return {}, text
    end = lines.index("---", 1)
    fields = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            fields[key.strip()] = value.strip().strip("\"'")
    return fields, "\n".join(lines[end + 1:])


class SkillTest(unittest.TestCase):
    """The skill Troy types to run troy-init."""

    @classmethod
    def setUpClass(cls):
        """Reads SKILL.md once."""
        cls.text = SKILL.read_bytes().decode("utf-8") if SKILL.is_file() else ""
        cls.fields, cls.body = split_skill(cls.text)

    def test_skill_front_matter_names_troy_init(self):
        """The front matter's name is troy-init."""
        self.assertEqual(self.fields.get("name"), "troy-init")

    def test_skill_runs_only_when_troy_types_it(self):
        """The front matter sets disable-model-invocation to true."""
        self.assertEqual(self.fields.get("disable-model-invocation"), "true")

    def test_skill_has_a_description(self):
        """The front matter has a description that is not empty."""
        self.assertNotEqual(self.fields.get("description", ""), "")

    def test_skill_names_the_three_steps(self):
        """The text names setup, lang, and upgrade."""
        for step in ("setup", "lang", "upgrade"):
            with self.subTest(step=step):
                self.assertRegex(self.body, rf"\b{step}\b")

    def test_skill_names_the_engine_and_the_pr_flow_commands(self):
        """The text names the engine and every command of the PR flow (design 7)."""
        for text in NAMED_TEXTS:
            with self.subTest(text=text):
                self.assertIn(text, self.body)

    def test_skill_no_longer_switches_to_main(self):
        """The PR flow neither switches to main nor pulls it (F07 design 12)."""
        for text in GONE_TEXTS:
            with self.subTest(text=text):
                self.assertNotIn(text, self.body)

    def test_skill_merge_step_detaches_first_and_fetches_last(self):
        """Step 8 detaches before ``gh pr merge`` and runs ``git fetch origin`` after it."""
        lines = [line for line in self.body.split("\n") if "gh pr merge" in line]
        self.assertEqual(len(lines), 1, lines)
        line = lines[0]
        merge = line.find("gh pr merge")
        self.assertIn("git switch --detach", line[:merge])
        self.assertIn("git fetch origin", line[merge:])

    def test_skill_language_step_section_names_its_commands(self):
        """The Language step section names both packs, the options, branch, and subjects."""
        text = section(self.body, "## Language step")
        self.assertNotEqual(text.strip(), "")
        for name in LANGUAGE_STEP_TEXTS:
            with self.subTest(text=name):
                self.assertIn(name, text)

    def test_skill_language_step_is_no_longer_unbuilt(self):
        """The Language step section no longer says the step is not built yet."""
        text = section(self.body, "## Language step")
        self.assertNotEqual(text.strip(), "")
        self.assertNotRegex(text, re.compile(r"not (yet )?built|built yet", re.I))

    def test_skill_forbids_git_add_all(self):
        """Every sentence that mentions git add -A says not to use it."""
        sentences = [s for s in re.split(r"(?<=[.!?:])\s+", self.body) if "git add -A" in s]
        self.assertNotEqual(sentences, [])
        for sentence in sentences:
            with self.subTest(sentence=sentence):
                self.assertRegex(sentence, re.compile(r"\b(never|not|no)\b", re.I))


class BranchRuleSkillTest(unittest.TestCase):
    """troy-init's SKILL.md adds R21's branch rule and the check's ruleset (design 4.7, 11.1)."""

    @classmethod
    def setUpClass(cls):
        """Reads SKILL.md once."""
        cls.fields, cls.body = split_skill(read_skill(SKILL))

    def test_skill_names_the_branch_rule_calls_and_the_checks_ruleset(self):
        """The probe, the rules read, the POST with --input, and the check's ruleset by name."""
        for text in BRANCH_RULE_TEXTS:
            with self.subTest(text=text):
                self.assertTrue(text in self.body, f"{text!r} is not in the skill")

    def test_skill_runs_branch_rule_with_both_answer_files(self):
        """One line names the engine's branch-rule with --rules and --rulesets."""
        lines = [line for line in self.body.split("\n") if "branch-rule" in line
                 and re.search(r"--rules(?!ets)", line) and "--rulesets" in line]
        self.assertNotEqual(lines, [])

    def test_skill_probe_403_names_the_plan(self):
        """A paragraph about the branch rule names the 403 and the plan's message."""
        found = [block for block in paragraphs(self.body)
                 if "403" in block and PLAN_403 in block and RULE_WORDS.search(block)]
        self.assertNotEqual(found, [])

    def test_skill_reads_the_rules_again_after_the_post(self):
        """After the POST, the text reads the rules again (design 4.7, item 5)."""
        position = self.body.find(POST)
        self.assertNotEqual(position, -1, f"{POST!r} is not in the skill")
        tail = self.body[position + len(POST):]
        again = [s for s in sentences(tail) if re.search(r"\bagain\b", s, re.I)
                 and re.search(r"\brules?\b", s, re.I)]
        self.assertTrue(re.search(r"branch-rule|rules/branches/main", tail) or again,
                        "nothing after the POST reads the rules again")

    def test_skill_asks_for_the_private_repository_with_the_branch_rule(self):
        """The question to create the private repository names the branch rule."""
        lines = [line for line in self.body.split("\n") if "private" in line
                 and re.search(r"\bcreate\b", line) and RULE_WORDS.search(line)]
        self.assertNotEqual(lines, [])

    def test_skill_keeps_existing_rulesets_as_they_are(self):
        """A sentence says the repository's own rulesets (`existing`) stay as they are."""
        keep = re.compile(r"\bstay|as (they|it) (are|is)|never (change|delete|touch)|unchanged"
                          r"|untouched|\bleave", re.I)
        found = [s for s in sentences(self.body) if re.search(r"ruleset|`existing`", s, re.I)
                 and keep.search(s)]
        self.assertNotEqual(found, [])

    def test_skill_takes_a_refused_call_to_troy(self):
        """A sentence says that a call the permissions refuse goes to Troy."""
        found = [s for s in sentences(self.body)
                 if re.search(r"refus|\bden(y|ies|ied)\b", s, re.I) and "Troy" in s]
        self.assertNotEqual(found, [])

    def test_skill_still_creates_a_private_repository(self):
        """gh repo create and --private stay in the text."""
        for text in ("gh repo create", "--private"):
            with self.subTest(text=text):
                self.assertTrue(text in self.body, f"{text!r} is not in the skill")

    def test_skill_drops_the_classic_required_check_step(self):
        """The old step that marked troy-mode checks required by branch protection is gone."""
        for text in GONE_REQUIRED_CHECK_TEXTS:
            with self.subTest(text=text):
                self.assertFalse(text in self.body, f"{text!r} is still in the skill")


class EntrySkillBranchRuleTest(unittest.TestCase):
    """The entry skill's project setup and upgrade name the branch rule (design 8, F07)."""

    @classmethod
    def setUpClass(cls):
        """Reads skills/troy-mode/SKILL.md once."""
        cls.fields, cls.body = split_skill(read_skill(ENTRY_SKILL))

    def test_entry_skill_project_setup_names_the_branch_rule_among_the_questions(self):
        """Project setup names R21 and puts the branch rule in troy-init's questions."""
        text = section(self.body, "## Project setup")
        self.assertNotEqual(text.strip(), "")
        self.assertTrue("R21" in text, "Project setup does not name R21")
        lines = [line for line in text.split("\n")
                 if re.search(r"question", line, re.I) and RULE_WORDS.search(line)]
        self.assertNotEqual(lines, [])

    def test_entry_skill_upgrade_names_the_branch_rule(self):
        """Upgrade names the branch rule, which troy-init adds when it is missing."""
        text = section(self.body, "## Upgrade")
        self.assertNotEqual(text.strip(), "")
        self.assertTrue(re.search(r"branch rule|ruleset", text, re.I),
                        "Upgrade does not name the branch rule")


if __name__ == "__main__":
    unittest.main()
