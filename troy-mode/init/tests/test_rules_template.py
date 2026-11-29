"""Templates group (F06 design 8 and 11.1, D294): the rules templates follow the requirements.

Every R row of troy-mode/templates/rules.md has the ID, Type, and Enforced by
of an R row in section 6 of docs/troy-mode/requirements.md, and every R row
there has its row in the template; the same for the Chinese mirrors. The
template's columns are ID | Rule | Type | Enforced by | Scope | Since, and the
requirements' start with ID | Rule | Type | Enforced by. No template says that
round 3 escalates any more: since F18, the Architect rules at round 3 (R17).
"""

import re
import unittest

from init_helpers import PLUGIN_ROOT, read_text

TEMPLATES = PLUGIN_ROOT / "troy-mode/templates"
# Rules template -> the requirements document in the same language, and how it says "R01 to".
PAIRS = {
    "rules.md": ("docs/troy-mode/requirements.md", "R01 to "),
    "rules.zh-CN.md": ("docs/troy-mode/requirements.zh-CN.md", "R01 到 "),
}
R_ROW = re.compile(r"^\| (R\d{2}) \|")
CELL_SPLIT = re.compile(r"(?<!\\)\|")
ROUND_3_ESCALATES = (
    "After round 3 without agreement, troy-mode escalates",
    "3 轮仍未达成一致时，troy-mode 向 Troy 升级上报",
)
R17_ESCALATES = {"rules.md": "stops at 3 rounds and escalates", "rules.zh-CN.md": "升级上报"}


def cells(row: str) -> list:
    """The cells of a Markdown table row, stripped."""
    return [cell.strip() for cell in CELL_SPLIT.split(row.strip())[1:-1]]


def section_6(text: str) -> str:
    """Section 6 of a requirements document: from its '## 6.' heading to the next '## '."""
    lines = text.split("\n")
    start = next((i for i, line in enumerate(lines) if line.startswith("## 6.")), None)
    if start is None:
        return ""
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")),
               len(lines))
    return "\n".join(lines[start + 1:end])


def r_rows(text: str) -> list:
    """The R rows of a text as (ID, cells), in order."""
    return [(R_ROW.match(line).group(1), cells(line))
            for line in text.split("\n") if R_ROW.match(line)]


def id_type_enforced(rows: list) -> dict:
    """ID -> (Type, Enforced by) of R rows."""
    return {rule_id: (row[2], row[3]) for rule_id, row in rows if len(row) >= 4}


class RulesTemplateTest(unittest.TestCase):
    """troy-mode/templates/rules.md and its mirror against requirements section 6."""

    maxDiff = 20000

    @classmethod
    def setUpClass(cls):
        """Reads both templates and the R rows of both requirements' section 6."""
        cls.templates, cls.requirements = {}, {}
        for template, (requirements, _) in PAIRS.items():
            cls.templates[template] = read_text(TEMPLATES, template)
            cls.requirements[template] = r_rows(section_6(read_text(PLUGIN_ROOT, requirements)))

    def template_rows(self, template: str) -> list:
        """A template's R rows, after checking it has some and each ID once."""
        rows = r_rows(self.templates[template])
        ids = [rule_id for rule_id, _ in rows]
        self.assertNotEqual(ids, [], f"{template} has no R row")
        self.assertEqual(len(ids), len(set(ids)), f"{template} lists an R ID twice")
        for rule_id, row in rows:
            self.assertEqual(len(row), 6, f"{template} {rule_id} does not have six cells")
        return rows

    def requirements_rows(self, template: str) -> list:
        """The R rows of the requirements in the template's language, checked like a template's."""
        rows = self.requirements[template]
        ids = [rule_id for rule_id, _ in rows]
        self.assertNotEqual(ids, [], f"{PAIRS[template][0]} section 6 has no R row")
        self.assertEqual(len(ids), len(set(ids)), f"{PAIRS[template][0]} lists an R ID twice")
        return rows

    def test_every_template_r_row_matches_a_requirements_row(self):
        """Each R row of the template has the ID, Type, and Enforced by of a requirements row."""
        for template in PAIRS:
            expected = id_type_enforced(self.requirements_rows(template))
            for rule_id, row in self.template_rows(template):
                with self.subTest(template=template, rule=rule_id):
                    self.assertIn(rule_id, expected)
                    self.assertEqual((row[2], row[3]), expected[rule_id])

    def test_every_requirements_r_row_has_its_template_row(self):
        """Each R row of requirements section 6 has a row in the template of its language."""
        for template in PAIRS:
            with self.subTest(template=template):
                template_ids = {rule_id for rule_id, _ in self.template_rows(template)}
                missing = [rule_id for rule_id, _ in self.requirements_rows(template)
                           if rule_id not in template_ids]
                self.assertEqual(missing, [])

    def test_rules_templates_name_r01_to_the_last_requirements_rule(self):
        """The template comment and the change log name R01 to the last R rule of section 6."""
        for template, (_, prefix) in PAIRS.items():
            with self.subTest(template=template):
                last = self.requirements_rows(template)[-1][0]
                named = re.findall(re.escape(prefix) + r"(R\d{2})", self.templates[template])
                self.assertGreaterEqual(len(named), 2, f"{template} names no 'R01 to' range twice")
                self.assertEqual(set(named), {last})

    def test_r17_template_rows_no_longer_escalate(self):
        """R17's row in both templates no longer says that the loop escalates at 3 rounds."""
        for template, text in R17_ESCALATES.items():
            with self.subTest(template=template):
                rows = dict(r_rows(self.templates[template]))
                self.assertIn("R17", rows)
                self.assertNotIn(text, rows["R17"][1])


class Round3TemplateTest(unittest.TestCase):
    """No file under troy-mode/templates/ says that round 3 escalates (R17 since F18)."""

    def test_no_template_says_round_3_escalates(self):
        """Neither the English nor the Chinese wording of the old guidance is left."""
        paths = sorted(path for path in TEMPLATES.rglob("*") if path.is_file())
        self.assertNotEqual(paths, [])
        for path in paths:
            text = read_text(path.parent, path.name)
            for phrase in ROUND_3_ESCALATES:
                with self.subTest(path=path.relative_to(TEMPLATES).as_posix(), phrase=phrase):
                    self.assertFalse(phrase in text, f"{path.name} still says {phrase!r}")


if __name__ == "__main__":
    unittest.main()
