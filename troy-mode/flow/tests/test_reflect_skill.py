"""``reflect`` in the retrospective: the skill's section and PM8 (S9 contract section 6).

Written from the step S9 contract and F17 design 8 before the text. Two texts must give the
same retrospective: the entry skill's ``### Retrospective (D76)`` and the Product Manager's new
``### PM8 Retrospective`` in ``troy-mode/roles/product-manager.md``. Each test checks both, as
subtests, and fails when a text is missing. The checks hold to the exact strings the contract
gives, the routing table word for word, and for free prose to the key words it names. A
sentence is "negated" when it holds a word such as never, not, no, or without; a list item
counts with the line that leads into it, so a ``Never:`` list negates its items. Where a text
may name something only to forbid it (``skill-creator``, a tracker, ``reflect``'s step 5, a
skill edit, a Backlog item as a written rule, pasting or posting the digest), the check is
made at the clause that names it, not the sentence (``forbidden``): "Never ...: never edit a
skill, hand larger edits to ``skill-creator``" names it in a clause that does not forbid it.

Planted bugs of the S9 contract (section 9) caught here:

- 3 "an Accepted item is routed to a skill edit": ``test_no_skill_edit`` and
  ``test_routing_table``.
- 4 "a Backlog item is proposed as a written rule": ``test_backlog_item_is_a_check`` and
  ``test_routing_table``.
- 22 "the skill or PM8": says to follow ``reflect``'s step 5
  (``test_reflect_steps_2_to_4_only``); names ``skill-creator``
  (``test_skill_creator_only_where_forbidden``); gives a template that is not unchanged, or
  pastes the digest's text into a prompt in place of its path
  (``test_templates_unchanged_but_their_marks`` and ``test_digest_text_never_in_a_prompt``);
  lacks the routing table, or the two tables differ (``test_routing_table``). Its last item, the
  guide's page 05 and its mirror, is checked in dev ``test_s9_files.py``.

Choices where the contract is open: these may be named only in a clause that forbids them;
the second mark's line is checked as the contract writes it,
``retro's JSON report: <digest.report_path>``; each text has at least the contract's six
numbered steps.

Every test fails on ``origin/main`` (``fbdacea``), which has no PM8 and no ``reflect`` step.

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p test_reflect_skill.py -v
"""

import re
import unittest

from flow_helpers import PLUGIN_ROOT
from test_entry_skill import SKILL, section, sentences, split_skill, table_rows

PRODUCT_MANAGER = PLUGIN_ROOT / "troy-mode/roles/product-manager.md"
SKILL_HEADING = "### Retrospective (D76)"
PM8_HEADING = "### PM8 Retrospective"
# The routing table, word for word (contract 6, "The routing table").
ROUTING_HEADER = ["`reflect`'s output", "In the retrospective"]
ROUTING = [
    ["Accepted, about the project's code, tests, or documents",
     "A proposal for a project rule, through the rule change flow (F09)"],
    ["Accepted, about a troy-mode role, the engine, or a tstack skill",
     "A proposal for a rule for every project: a tstack issue (F09 D83)"],
    ["Backlog: a check would enforce it",
     "The proposal's level is a check (F09 D79), as `reflect`'s step 4 and requirements 5.8 "
     "both prefer"],
    ["Rejected", "One line each under \"Dropped\""],
]
NEGATION = re.compile(r"(?i)\b(never|not|no|none|nothing|without|nor|neither|don't|doesn't|"
                      r"isn't|cannot|can't|must not)\b")
BULLET = re.compile(r"^\s*(?:[-*]|\d+\.)\s+")


def read(path) -> str:
    """A file's text with LF line endings, or "" when it is missing."""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n") if path.is_file() else ""


def units(text: str) -> list:
    """The text's sentences; a list item's sentences are led by the line before its list when
    that line ends with ``:``, so the items of ``Never:`` read as never."""
    found, lead = [], ""
    for line in text.split("\n"):
        if re.match(r"^\s*[-*]\s+", line):
            found += [f"{lead} {part}".strip() for part in sentences(line)]
            continue
        if not line.strip():
            continue
        lead = line.strip() if line.rstrip().endswith(":") else ""
        found += sentences(line)
    return found


def negated(sentence: str) -> bool:
    """Whether a sentence says not to do what it names."""
    return bool(NEGATION.search(sentence))


# A clause: the text between commas, semicolons, and colons.
CLAUSE = re.compile(r"[^,;:]+")
# A lead before a colon that is a negation alone, which governs the list after it: "Never: ...,
# use X, or ...". "Never follow step 5 here: ..." is a sentence of its own, not such a lead.
NEGATED_LEAD = re.compile(r"(?i)^\W*(?:never|not|no|don't|do not|must not)\b\W*(?:\w+\W*){0,4}$")
# A negation right after a place: "X is never used", "X must not be used".
NEGATED_AFTER = re.compile(r"(?i)^\W*(?:(?:is|are|must|may|should|can|will)\s+)?"
                           r"(?:never|not|cannot|can't|isn't|mustn't)\b")
# A word that turns a clause from what it forbids to what it asks: "never X but use Y".
TURN = re.compile(r"(?i)\b(?:but|then|instead|yet|so)\b")


def places(sentence: str, pattern: str, *also: str) -> list:
    """Each place where ``pattern`` matches inside one clause of the sentence that also matches
    every regex of ``also``, as ``(the matched text, whether the place forbids it)``. A place
    forbids it when its clause holds a negation before it with no "but" or "then" between them,
    or in the matched text ("edit no skill"), or right after it, or when the clause is in the
    list after a colon whose lead is a negation alone (``NEGATED_LEAD``)."""
    head, colon, _ = sentence.partition(":")
    governed = bool(colon) and bool(NEGATED_LEAD.match(re.split(r"[,;]", head)[-1]))
    found = []
    for clause in CLAUSE.finditer(sentence):
        text = clause.group()
        if not all(re.search(regex, text) for regex in also):
            continue
        in_list = governed and clause.start() > len(head)
        for place in re.finditer(pattern, text):
            before = TURN.split(text[:place.start()])[-1]
            forbids = (NEGATION.search(before) or NEGATION.search(place.group())
                       or NEGATED_AFTER.match(text[place.end():]) or in_list)
            found.append((place.group(), bool(forbids)))
    return found


def forbidden(sentence: str, pattern: str, *also: str) -> bool:
    """Whether every place of ``places`` forbids what it names: a negation elsewhere in the
    sentence does not count, so "Never ... here: never X, do Y" does not forbid Y."""
    return all(forbids for _, forbids in places(sentence, pattern, *also))


def steps_of(text: str) -> list:
    """The numbered step lines (``1. ...``) of a text."""
    return [line for line in text.split("\n") if re.match(r"^\d+\. \S", line)]


class ReflectTextTests(unittest.TestCase):
    """The skill's ``Retrospective (D76)`` and ``PM8 Retrospective`` (contract 6)."""

    @classmethod
    def setUpClass(cls):
        """Cuts out both sections; "" for one that is missing."""
        _, body = split_skill(read(SKILL))
        cls.texts = {"skill": section(body, SKILL_HEADING),
                     "PM8": section(read(PRODUCT_MANAGER), PM8_HEADING)}

    def assert_present(self, name: str, text: str) -> None:
        """A text's section is there."""
        self.assertTrue(text.strip(), f"{name}: the section is missing")

    # ------------------------------------------------------------ steps 1 to 3

    def test_gather_writes_the_digest(self):
        """Step 1: ``retro --tag <tag> --digest`` gathers the evidence, and ``digest.path``
        names the digest."""
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                self.assertIn("retro --tag <tag> --digest", text)
                self.assertIn("digest.path", text)

    def test_reads_reflect_and_its_adapter(self):
        """Step 3: read ``skills/reflect/SKILL.md`` and the Claude Code adapter it names."""
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                self.assertIn("skills/reflect/SKILL.md", text)
                self.assertRegex(text, r"(?i)\badapter\b")

    def test_reflect_steps_2_to_4_only(self):
        """Planted bug 22 "says to follow ``reflect``'s step 5": the text says steps 2 to 4;
        every place that names ``reflect``'s step 5 or 6 forbids it at its clause
        (``forbidden``), and one forbids step 5."""
        step = r"(?i)reflect\W*'?s steps? (?:5|6)\b|\bsteps? 5 (?:or|and) 6\b"
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                self.assertRegex(text, r"(?i)\bsteps 2 to 4\b")
                later = [s for s in units(text) if re.search(step, s)]
                self.assertTrue([s for s in later
                                 if any(forbids and re.search(r"\b5\b", words)
                                        for words, forbids in places(s, step))],
                                "no sentence says never to follow reflect's step 5")
                self.assertEqual([s for s in later if not negated(s) or not forbidden(s, step)],
                                 [])

    def test_three_reviewers_in_one_message(self):
        """The judgment, tooling, and divergent reviewers start together, in one message with
        three ``Agent`` calls, each ``general-purpose``."""
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                for word in (r"\bjudgment\b", r"\btooling\b", r"\bdivergent\b", r"\bone message\b"):
                    self.assertRegex(text, "(?i)" + word)
                self.assertRegex(text, r"\bAgent\b")
                self.assertIn("general-purpose", text)

    def test_templates_unchanged_but_their_marks(self):
        """Planted bug 22 "a template that is not unchanged": each prompt is its template from
        ``skills/reflect/references/``, unchanged except that ``<ABSOLUTE_PATH>`` becomes
        ``digest.path`` and ``<DIGEST IF FILE PATH UNAVAILABLE>`` the line
        ``retro's JSON report: <digest.report_path>``; ``synthesizer.md`` is unchanged too."""
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                all_units = units(text)
                self.assertTrue([s for s in all_units if "skills/reflect/references/" in s
                                 and re.search(r"(?i)\bunchanged\b", s)],
                                "no sentence gives the templates unchanged")
                self.assertTrue([s for s in all_units if "synthesizer.md" in s
                                 and re.search(r"(?i)\bunchanged\b", s)],
                                "no sentence gives synthesizer.md unchanged")
                self.assertTrue([s for s in all_units if "<ABSOLUTE_PATH>" in s
                                 and "digest.path" in s],
                                "<ABSOLUTE_PATH> is not given digest.path")
                self.assertTrue([s for s in all_units if "<DIGEST IF FILE PATH UNAVAILABLE>" in s
                                 and "retro's JSON report: <digest.report_path>" in s],
                                "the second mark is not given retro's JSON report's line")

    def test_digest_text_never_in_a_prompt(self):
        """Planted bug 22 "pastes the digest's text into a prompt in place of its path": no
        sentence says to paste, inline, copy, or include the digest's text or content, unless
        each clause that says so forbids it (``forbidden``); the old "No transcript path is
        given" is gone."""
        verb = (r"(?i)\b(?:paste[sd]?|pasting|inline[sd]?|inlining|cop(?:y|ies|ied)|include[sd]?"
                r"|including|insert[sd]?|type[sd]?)\b")
        digest, words = r"(?i)\bdigest", r"(?i)\b(?:text|content|contents|lines)\b"
        # The verb, up to the last word of the digest's text in its clause when one follows.
        place = verb + r"(?:[^,;:]*(?:\bdigest|\b(?:text|content|contents|lines)\b))?"
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                found = [s for s in units(text)
                         if re.search(verb, s) and re.search(digest, s) and re.search(words, s)
                         and (not negated(s) or not forbidden(s, place, digest, words))]
                self.assertEqual(found, [])
                self.assertNotIn("No transcript path is given", text)

    def test_models_and_their_defaults(self):
        """Models from ``reflect``'s lines of the model rule, else ``opus`` with ``xhigh`` for
        judgment and ``sonnet`` with ``xhigh`` for tooling."""
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                for word in ("opus", "sonnet", "xhigh"):
                    self.assertIn(word, text)
                all_units = units(text)
                self.assertTrue([s for s in all_units if "sonnet" in s and "tooling" in s])
                self.assertTrue([s for s in all_units if "opus" in s and "judgment" in s])

    def test_reviewers_change_nothing(self):
        """The reviewers are read-only; ``git status`` is checked afterward."""
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                self.assertRegex(text, r"(?i)\bread-only\b")
                self.assertIn("git status", text)

    def test_no_transcript_skips_reflect(self):
        """When ``digest.found`` is false, ``reflect`` is skipped and the message says so."""
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                self.assertTrue([s for s in units(text) if "digest.found" in s
                                 and re.search(r"(?i)\bskip", s)], "digest.found does not skip")

    # ------------------------------------------------------------ steps 4 to 6

    def test_routing_table(self):
        """Planted bugs 3, 4, and 22 "lacks the routing table, or the two tables differ": the
        header and the four rows word for word, in both texts."""
        tables = {}
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                rows = table_rows(text)
                self.assertIn(ROUTING_HEADER, rows)
                start = rows.index(ROUTING_HEADER) + 1
                tables[name] = rows[start:start + len(ROUTING)]
                self.assertEqual(tables[name], ROUTING)
        if len(tables) == 2:
            self.assertEqual(tables["skill"], tables["PM8"])

    def test_no_skill_edit(self):
        """Planted bug 3: no sentence says to edit, modify, or rewrite a skill, unless each
        clause that says so forbids it (``forbidden``); one clause forbids editing a skill."""
        edit = (r"(?i)\b(?:edit|edits|edited|editing|modify|modifies|rewrite|rewrites|"
                r"patch|patches)\b[^.]*\bskills?\b")
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                found = [s for s in units(text) if re.search(edit, s)]
                self.assertEqual([s for s in found if not negated(s) or not forbidden(s, edit)],
                                 [])
                self.assertTrue([s for s in found
                                 if any(forbids for _, forbids in places(s, edit))],
                                "no sentence forbids a skill edit")

    def test_backlog_item_is_a_check(self):
        """Planted bug 4: no sentence about Backlog makes it a written rule or a doc rule,
        unless each clause that names both forbids it (``forbidden``)."""
        rule = r"(?i)\b(?:written|doc|document) rule"
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                found = [s for s in units(text) if "Backlog" in s and re.search(rule, s)
                         and (not negated(s) or not forbidden(s, rule, "Backlog"))]
                self.assertEqual(found, [])
                self.assertRegex(text, r"(?i)\bcheck would enforce\b")

    def test_one_message_with_the_proposals(self):
        """Step 5: one message to Troy (W5) with ``Proposals from the sessions`` and
        ``Dropped``, the same report on the release PR as ``Retrospective: <tag>``."""
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                for words in ("W5", "Proposals from the sessions", "Dropped",
                              "Retrospective: <tag>"):
                    self.assertIn(words, text)

    def test_digest_never_posted(self):
        """Contract 5: a negated sentence says the digest is never posted, attached, or
        committed; no sentence posts the digest, unless each clause that does forbids it
        (``forbidden``); the report quotes none of Troy's messages."""
        post = r"(?i)\bpost\w*\b[^,;:]*\bdigest\b|\bdigest\b[^,;:]*\bpost\w*"
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                all_units = units(text)
                words = (r"(?i)\bdigest", r"(?i)\bnever\b", r"(?i)\bpost", r"(?i)\battach",
                         r"(?i)\bcommit")
                self.assertTrue([s for s in all_units
                                 if all(re.search(word, s) for word in words)],
                                "no sentence: the digest is never posted, attached, or committed")
                posts = [s for s in all_units
                         if re.search(r"(?i)\bpost\w*\b[^.]*\bdigest\b", s) and not negated(s)
                         or not forbidden(s, post)]
                self.assertEqual(posts, [])
                self.assertRegex(text, r"(?i)\bnone of Troy's messages\b")

    def test_skill_creator_only_where_forbidden(self):
        """Planted bug 22 "names ``skill-creator``": it is named, and every place that names it
        forbids it at that clause (``forbidden``)."""
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                found = [s for s in units(text) if "skill-creator" in s]
                self.assertTrue(found, "no sentence forbids skill-creator")
                self.assertEqual([s for s in found if not forbidden(s, "skill-creator")], [])

    def test_never_a_tracker_and_the_rule_wins(self):
        """Never file a Backlog item to a tracker: a tracker is named, and every place that
        names one forbids it at that clause (``forbidden``); troy-mode's rule wins (requirements
        4.1)."""
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                found = [s for s in units(text) if "tracker" in s]
                self.assertTrue(found, "no sentence forbids a tracker")
                self.assertEqual([s for s in found if not forbidden(s, "tracker")], [])
                self.assertIn("requirements 4.1", text)

    def test_numbered_steps(self):
        """Each text gives the retrospective's steps, at least the contract's six."""
        for name, text in self.texts.items():
            with self.subTest(text=name):
                self.assert_present(name, text)
                self.assertGreaterEqual(len(steps_of(text)), 6, steps_of(text))

    # ------------------------------------------------------------ PM8 alone

    def test_pm8_follows_pm7(self):
        """``### PM8 Retrospective`` is the task right after ``### PM7 Ruling``."""
        heads = [line.strip() for line in read(PRODUCT_MANAGER).split("\n")
                 if re.match(r"^### PM\d+ ", line)]
        self.assertEqual(heads[-2:], ["### PM7 Ruling", PM8_HEADING])

    def test_pm8_when_line(self):
        """PM8's ``When:`` names the release's step ``retro``, after the tag (requirements 5.5
        item 7)."""
        text = self.texts["PM8"]
        when = [line for line in text.split("\n") if line.startswith("When:")]
        self.assertEqual(len(when), 1, text[:400])
        for words in ("retro", "after the tag", "5.5 item 7"):
            self.assertIn(words, when[0])

    def test_pm8_changes_no_tstack_file(self):
        """PM8 says that it changes no file of tstack's."""
        self.assertRegex(self.texts["PM8"], r"(?i)\bno file of tstack")


if __name__ == "__main__":
    unittest.main()
