"""role_inputs per case: the brief, with the plugin copy's folder written as ``<plugin>``.

Written from F16 design 1.16, section 9.2, before the code changes.
``affected.role_inputs(case, plugin, project, env)`` gives the rendered brief prompt as
``"brief"``. Each version of the plugin is copied to its own folder, so a brief that names a
plugin file by its absolute path, ``(plugin / rel).as_posix()``, as the Architect's has since
F17 step 2, differed between the base and the head even when the two were the same commit. Now
the ``"brief"`` value has the copy's folder, its ``as_posix()`` form, written as ``<plugin>``:
two identical copies in different folders give equal briefs, and a brief still differs when the
file it names differs in its path relative to the plugin.

Fixtures. Three fake plugin folders, each named ``tstack`` under its own scratch folder: a base,
a twin with the same files, and another whose ``cards.py`` names card-b instead of card-a. Each
holds the Architect's agent file, ``common.md``, ``cards.py``, and the two cards' SKILL.md.
``affected.flow`` and ``affected.write_input`` are mocked, so no engine and no git runs: the
fake ``flow`` gives ar-card a brief that names, twice, the card that its copy's ``cards.py``
names, by its absolute path in that copy, and gives ar-plain a brief that names no plugin path.

On the current code (``eb7bfd1``) each brief holds its own copy's folder, so these tests fail
there: ``test_two_identical_copies_give_equal_inputs`` and
``test_the_folder_is_written_plugin``. Two pass there by design, as behavior the change keeps:
``test_a_different_file_path_still_differs`` and
``test_a_brief_without_a_plugin_path_is_unchanged``.

Planted bug of F16 design 1.16 caught here: "the brief compared with each copy's folder in it":
``test_two_identical_copies_give_equal_inputs`` and ``test_the_folder_is_written_plugin``.
"""

import unittest
from pathlib import Path
from unittest import mock

from exam_helpers import case_data, new_dir, write_case, write_file
from troyexam import affected
from troyexam.cases import load_case

ARCHITECT = "agents/troy-architect.md"
COMMON = "troy-mode/roles/common.md"
CARDS = "troy-mode/flow/troyflow/cards.py"
CARD_A = "skills/card-a/SKILL.md"
CARD_B = "skills/card-b/SKILL.md"
PLUGIN_FILES = {
    ARCHITECT: "# Architect\n\nRead the brief first.\n",
    COMMON: "# Common\n\nWrite plainly.\n",
    CARDS: f'CARD = "{CARD_A}"\n',
    CARD_A: "# Card A\n",
    CARD_B: "# Card B\n",
}
# The cases: ID mapped to (role, task, item).
CASES = {
    "ar-plain": ("architect", "AR2", "F02"),
    "ar-card": ("architect", "AR2", "F03"),
}
PLAIN = ("Task: AR2, review the interface design of F02.\nItem: F02\n"
         "Read first:\n- docs/rules.md\nInput: None\n")


def card_prompt(path: str) -> str:
    """ar-card's rendered prompt, which names the card at path twice."""
    return (f"Task: AR2, review the interface design of F03. Apply the card at {path}.\n"
            f"Item: F03\nRead first:\n- docs/rules.md\n- {path}\nInput: None\n")


def fake_flow(python, plugin, project, env, *args):
    """A stand-in for affected.flow: gives the brief report for the task and item in args.

    ar-card's brief names the card that the copy's cards.py names, by its absolute path.
    """
    plugin = Path(plugin)
    item = args[args.index("--item") + 1]
    if item == "F02":
        prompt = PLAIN
    else:
        card = (plugin / CARDS).read_text(encoding="utf-8").split('"')[1]
        prompt = card_prompt((plugin / card).as_posix())
    return {"command": "brief", "ok": True, "notes": [], "problems": [], "prompt": prompt}


def make_plugin(prefix: str, changes: dict = None) -> Path:
    """A fake plugin folder, ``tstack`` under a new scratch folder, with changes applied."""
    plugin = new_dir(prefix) / "tstack"
    for rel, content in {**PLUGIN_FILES, **(changes or {})}.items():
        write_file(plugin, rel, content)
    return plugin


def make_cases() -> dict:
    """Each case of CASES, loaded from its own case folder."""
    root = new_dir("brfcases")
    found = {}
    for case_id, (role, task, item) in CASES.items():
        folder = write_case(root / case_id, case_data(case_id, role=role, task=task, item=item))
        found[case_id] = load_case(folder)
    return found


def inputs_of(cases: dict, plugin: Path, project: Path) -> dict:
    """role_inputs of every case with one plugin, flow and write_input mocked."""
    with mock.patch.object(affected, "flow", fake_flow), \
            mock.patch.object(affected, "write_input", return_value=None):
        return {case_id: affected.role_inputs(case, plugin, project, {})
                for case_id, case in cases.items()}


class BriefPluginFolderTests(unittest.TestCase):
    """affected.role_inputs writes the copy's folder in the brief as ``<plugin>`` (9.2)."""

    @classmethod
    def setUpClass(cls):
        """The inputs of every case with the base, its twin, and the copy that names card-b."""
        cases = make_cases()
        project = new_dir("brfproject")
        cls.base_plugin = make_plugin("brfbase")
        cls.twin_plugin = make_plugin("brftwin")
        cls.base = inputs_of(cases, cls.base_plugin, project)
        cls.twin = inputs_of(cases, cls.twin_plugin, project)
        cls.other = inputs_of(cases, make_plugin("brfother", {CARDS: f'CARD = "{CARD_B}"\n'}),
                              project)

    def test_two_identical_copies_give_equal_inputs(self):
        """Two copies with the same files in different folders: ar-card's briefs are equal,
        and so are its inputs and ar-plain's, so neither case is affected."""
        self.assertNotEqual(self.base_plugin.as_posix(), self.twin_plugin.as_posix())
        self.assertEqual(self.base["ar-card"]["brief"], self.twin["ar-card"]["brief"])
        for case_id in CASES:
            with self.subTest(case=case_id):
                self.assertEqual(self.base[case_id], self.twin[case_id])

    def test_the_folder_is_written_plugin(self):
        """ar-card's brief names the card as ``<plugin>/skills/card-a/SKILL.md``, both times,
        and holds neither copy's folder."""
        for name, inputs in (("base", self.base), ("twin", self.twin)):
            with self.subTest(copy=name):
                brief = inputs["ar-card"]["brief"]
                self.assertEqual(brief, card_prompt("<plugin>/" + CARD_A))
                for plugin in (self.base_plugin, self.twin_plugin):
                    self.assertNotIn(plugin.as_posix(), brief)

    def test_a_different_file_path_still_differs(self):
        """The copy whose cards.py names card-b: ar-card's brief differs from the base's, and
        names card-b's path and not card-a's."""
        brief = self.other["ar-card"]["brief"]
        self.assertNotEqual(self.base["ar-card"]["brief"], brief)
        self.assertIn(CARD_B, brief)
        self.assertNotIn(CARD_A, brief)

    def test_a_brief_without_a_plugin_path_is_unchanged(self):
        """ar-plain's brief names no plugin path: it is the fake flow's prompt, with each copy
        (unchanged)."""
        for inputs in (self.base, self.twin, self.other):
            self.assertEqual(inputs["ar-plain"]["brief"], PLAIN)


if __name__ == "__main__":
    unittest.main()
