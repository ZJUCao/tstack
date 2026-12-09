"""``retro --digest``: the size limit of 200,000 characters (S9 contract section 4).

Written from the step S9 contract before the code. One transcript folder, read with
``--transcripts``, and no PR (the fake gh serves none), so the waits and findings say ``None.``.
Its ten oldest lines, T0 to T9, are one minute apart, in this order: a role run (DV1 F02), a
hook refusal, a hang, a usage-limit stop, a message from Troy, a role run (TE1 F02), a
permission refusal, a hang, a message from Troy, and at T9 a message from Troy and then, in the
same second and read after it, a compaction. After them come 950 messages from Troy and, newest,
a role run (TM1 F02), a refusal, and a hang.

- P, the probe, has 100-character messages. Its file gives the exact lengths the engine writes,
  so the fixture can size the other two.
- E has the same lines with longer messages, so its file is exactly 200,000 characters: it is
  kept whole.
- O is E plus a few newest messages, sized so that leaving out the nine oldest lines is not
  enough and the ten oldest are, with a margin of 12 characters each way for what the contract
  leaves open (a blank line around the ``Left out`` line, ``1 stop`` or ``1 stops``). The tie at
  T9 goes by section order, so the compaction is the tenth line left out, and Troy's message at
  T9 stays. Both stops are left out, so that section says ``None.``.

P runs first; E (on P's clone) and O (on another) then run side by side.

Planted bug 8 of the S9 contract (section 9) caught here:

- "the newest lines are left out instead of the oldest": ``test_oldest_lines_go_first``.
- "``>=`` is used for ``>`` at 200,000": ``test_exactly_the_limit_is_kept_whole``.
- "the ``Left out`` line is missing, or its counts are wrong": ``test_left_out_line``.

Every test fails on ``origin/main`` (``fbdacea``), where ``retro`` has no ``--digest``.

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p test_retro_digest_limit.py -v
"""

import math
import unittest

from digest_helpers import (
    DV, KINDS, STEPS, TE, TM, Folder, api_error, brief, clock, compaction, empty_config,
    header_lines, listed, read_digest, release_times, run_retro, say, section_lines, tool_call,
    tool_result, troy, user,
)
from flow_helpers import Fakes, FlowCase, Project, new_dir, parallel

LIMIT = 200_000
COUNT = 950  # messages from Troy between T9 and the newest lines
FILL = "abcdefghijklmnopqrstuvwxyz" * 10
MARGIN = 12
SID = "5e55e900-0000-4000-8000-000000000000"
# The section of each of T0 to T9's lines.
OLDEST = ("Role runs", "Refused tool calls", "Commands that hung or hit their time limit",
          "Usage-limit stops and compactions", "Troy's messages", "Role runs",
          "Refused tool calls", "Commands that hung or hit their time limit", "Troy's messages",
          "Usage-limit stops and compactions")


def text_of(prefix: str, length: int) -> str:
    """A message of exactly ``length`` characters that starts with ``prefix``."""
    text = (prefix + " " + FILL * 2)[:length]
    assert len(text) == length and not text.endswith(" "), (prefix, length)
    return text


def left_out_line(count: int, newest: int, stops: str) -> str:
    """The ``Left out`` line for the ``count`` oldest lines (contract 3, "The header")."""
    return (f"Left out for the size limit: the {count} oldest lines, up to {clock(newest)}: "
            f"2 role runs, 2 refused tool calls, 2 hung commands, {stops}, "
            "2 messages from Troy.")


def raw_sections(text: str) -> dict:
    """Each section's non-blank lines as written, by its name."""
    found, current = {}, None
    for line in text.split("\n"):
        if line.startswith("## "):
            current = line[3:].strip()
            found[current] = []
        elif current is not None and line.strip():
            found[current].append(line)
    return found


def split_lengths(total: int) -> list:
    """Message lengths, each 20 to 200, whose lines (22 more characters each) sum to ``total``."""
    count = max(1, math.ceil(total / 222))
    texts = total - 22 * count
    lengths = [texts // count] * count
    lengths[-1] += texts - sum(lengths)
    assert all(20 <= n <= 200 for n in lengths), (total, lengths)
    return lengths


class SizeLimitTests(FlowCase):
    """The probe, the file of exactly 200,000 characters, and the file over it."""

    @classmethod
    def setUpClass(cls):
        """Runs P, sizes E and O from P's file, and runs them side by side."""
        cls.x, cls.y = Project(STEPS), Project(STEPS)
        cls.r1, cls.r3 = release_times(cls.x)
        assert cls.r3 - cls.r1 >= 9000, "the v0.2.0 window is too short for the fixture"
        cls.config = empty_config()
        cls.t = [cls.r1 + 610 + 60 * k for k in range(10)]
        cls.probe = cls.run_case(cls.x, [100] * COUNT, [])
        cls.e_out = cls.o_out = None
        cls.extras: list = []
        if cls.probe.code != 0 or not isinstance(cls.probe.report, dict) \
                or not isinstance(cls.probe.report.get("digest"), dict):
            return
        _, probe_text = read_digest(cls.probe.report["digest"]["path"])
        grow = LIMIT - len(probe_text)
        assert 0 <= grow <= 100 * COUNT, f"cannot size E from P's {len(probe_text)} characters"
        lengths = [100 + min(100, max(0, grow - 100 * j)) for j in range(COUNT)]
        assert sum(lengths) - 100 * COUNT == grow
        sizes = [len(line) + 1 for line in cls.oldest_lines(probe_text)]
        nine, ten = sum(sizes[:9]), sum(sizes)
        low = nine - (len(left_out_line(9, cls.t[8], "1 stop")) + 1) + 1 + MARGIN
        high = ten - 6 - (len(left_out_line(10, cls.t[9], "2 stops")) + 1) - MARGIN
        assert low <= high, (sizes, low, high)
        cls.extras = split_lengths((low + high) // 2)
        cls.e_out, cls.o_out = parallel(
            lambda case: cls.run_case(*case),
            [(cls.x, lengths, []), (cls.y, lengths, cls.extras)])

    @classmethod
    def oldest_lines(cls, text: str) -> list:
        """T0 to T9's lines as the engine wrote them, from a file that holds them all."""
        sections = raw_sections(text)
        found = []
        for k, name in enumerate(OLDEST):
            lines = [line for line in sections.get(name, [])
                     if line.startswith(f"- {clock(cls.t[k])} |")]
            found.append(lines[0] if lines else "")
        return found

    @classmethod
    def run_case(cls, project: Project, lengths: list, extras: list):
        """Writes the folder and runs ``retro --tag v0.2.0 --digest --transcripts <it>``."""
        folder = Folder(new_dir("digest-limit"))
        t, r1 = cls.t, cls.r1
        records = [
            tool_call(t[1] - 3, "toolu_l1", "Write", {"file_path": "docs/x.md", "content": "x"}),
            tool_result(t[1], "toolu_l1", "PreToolUse:Write hook error: [guard]: the oldest"),
            tool_call(t[2] - 3, "toolu_l2", "Bash", {"command": "sleep 600"}),
            tool_result(t[2], "toolu_l2", "Command timed out after 2m 0.0s"),
            api_error(t[3], "5-hour limit reached - resets 3pm (UTC)", "rate_limit"),
            troy(t[4], "The oldest message one."),
            tool_call(t[6] - 3, "toolu_l6", "Bash", {"command": "rm -rf old"}),
            tool_result(t[6], "toolu_l6",
                        "Permission to use Bash with command rm -rf old has been denied."),
            tool_call(t[7] - 3, "toolu_l7", "Bash", {"command": "python -"}),
            tool_result(t[7], "toolu_l7", "Command timed out after 1m 0.0s"),
            troy(t[8], "The oldest message two."),
            troy(t[9], "The message at the compaction."),
            compaction(t[9], "auto", 50000),
        ]
        records += [troy(r1 + 1500 + 5 * j, text_of(f"Message {j:04d}", n))
                    for j, n in enumerate(lengths)]
        records += [tool_call(r1 + 7007, "toolu_g1", "Bash", {"command": "git push"}),
                    tool_result(r1 + 7010, "toolu_g1",
                                "PreToolUse:Bash hook error: [guard]: a newer refusal"),
                    tool_call(r1 + 7017, "toolu_g2", "Bash", {"command": "sleep 900"}),
                    tool_result(r1 + 7020, "toolu_g2", "Command timed out after 3m 0.0s")]
        records += [troy(r1 + 8010 + 60 * i, text_of(f"Newest {i}", n))
                    for i, n in enumerate(extras)]
        folder.session(SID, *records)
        for aid, kind, when, task in (("adv00901", DV, t[0], "DV1"), ("ate00901", TE, t[5], "TE1"),
                                      ("atm00901", TM, r1 + 7000, "TM1")):
            folder.agent(SID, aid, kind, user(when, brief(task, "F02")),
                         say(when + 5, "Summary: Done.\nChecks: None\nResult: done"))
        return run_retro(project, "v0.2.0", "--digest", fakes=Fakes(), config=cls.config,
                         transcripts=[folder.root])

    def digest_of(self, out) -> tuple:
        """A run's ``digest`` and its file's text; the run must have succeeded."""
        self.assertIsNotNone(out, f"the probe failed:\n{self.probe.describe()}")
        report = self.report_of(out, 0, "retro")
        self.assertIsInstance(report.get("digest"), dict, out.describe())
        _, text = read_digest(report["digest"]["path"])
        self.assertTrue(text, out.describe())
        return report["digest"], text

    def test_exactly_the_limit_is_kept_whole(self):
        """Planted bug 8 "``>=`` for ``>``": E's file is 200,000 characters, nothing is left
        out, there is no ``Left out`` line, and every line is in."""
        digest, text = self.digest_of(self.e_out)
        self.assertEqual((len(text), digest["chars"], digest["left_out"]), (LIMIT, LIMIT, 0))
        self.assertEqual(len(header_lines(text)), 3, header_lines(text))
        self.assertNotIn("Left out", text)
        self.assertEqual(digest["lines"], dict(zip(KINDS, (3, 3, 3, 0, 2, 3 + COUNT, 0))))
        self.assertNotIn("", self.oldest_lines(text))
        self.assertEqual(len(listed(text, "Troy's messages")), 3 + COUNT)

    def test_oldest_lines_go_first(self):
        """Planted bug 8 "the newest lines are left out": O's file leaves out T0 to T8 and T9's
        compaction, and keeps T9's message, every later message, and the newest lines."""
        digest, text = self.digest_of(self.o_out)
        self.assertEqual(self.oldest_lines(text), [""] * 10)
        troys = listed(text, "Troy's messages")
        self.assertEqual(troys[0], f"- {clock(self.t[9])} | The message at the compaction.")
        self.assertEqual(len(troys), 1 + COUNT + len(self.extras))
        for i in range(len(self.extras)):
            self.assertTrue([line for line in troys if f"| Newest {i} " in line], i)
        for name, words in (("Role runs", "| TM1 | F02 |"), ("Refused tool calls", "a newer"),
                            ("Commands that hung or hit their time limit", "after 3m")):
            lines = listed(text, name)
            with self.subTest(section=name):
                self.assertEqual(len(lines), 1, lines)
                self.assertIn(words, lines[0])

    def test_left_out_line(self):
        """Planted bug 8 "the ``Left out`` line missing or its counts wrong": after the Read
        line, the ten oldest up to T9, by kind, adding up to 10; ``left_out`` 10, the file
        within the limit, and ``lines`` counted before the limit."""
        digest, text = self.digest_of(self.o_out)
        header = header_lines(text)
        self.assertEqual(len(header), 4, header)
        self.assertTrue(header[2].startswith("Read: "), header)
        self.assertEqual(header[3], left_out_line(10, self.t[9], "2 stops"))
        self.assertEqual(digest["left_out"], 10)
        self.assertEqual(digest["chars"], len(text))
        self.assertLessEqual(len(text), LIMIT)
        self.assertEqual(digest["lines"], dict(zip(KINDS, (3, 3, 3, 0, 2,
                                                           3 + COUNT + len(self.extras), 0))))

    def test_emptied_section_says_none(self):
        """Both stops are left out, so their section says ``None.``; the sections without
        lines (no PR) say ``None.`` too."""
        _, text = self.digest_of(self.o_out)
        sections = section_lines(text)
        for name in ("Usage-limit stops and compactions", "Waits for Troy", "Review findings"):
            with self.subTest(section=name):
                self.assertEqual(sections.get(name), ["None."])

    def test_ties_go_by_section_order(self):
        """At T9 the message was read before the compaction, but stops come before Troy's
        messages: the compaction is left out and the message stays."""
        _, text = self.digest_of(self.o_out)
        self.assertNotIn("50,000 tokens before", text)
        self.assertIn("The message at the compaction.", text)


if __name__ == "__main__":
    unittest.main()
