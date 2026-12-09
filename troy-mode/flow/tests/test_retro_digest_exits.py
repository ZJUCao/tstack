"""``retro --digest``: no transcript found, and the exit codes 1 and 2 (S9 contract 1, 3, and 7).

Written from the step S9 contract before the code. Clone R runs, side by side:

- the control: ``retro --tag v0.2.0 --digest --json`` with a ``CLAUDE_CONFIG_DIR`` whose
  ``projects`` is empty, so no session file is read (exit 0, ``found`` false);
- ``--tag v0.3.0``, which has no release commit (exit 1);
- ``--tag v0.2``, which is not ``vMAJOR.MINOR.PATCH`` (exit 2);
- ``--tag v0.1.0 --transcripts <folder>`` without ``--digest`` (exit 2);
- ``--tag v0.1.0 --digest`` with a gh that fails every call (exit 2);
- ``--digest`` with ``--repo`` a folder that is no git repository (exit 2).

Clone U's ``<common git folder>/troy-mode/retro`` is a file, so neither file can be written
(exit 2). On ``origin/main`` (``fbdacea``) ``retro`` refuses ``--digest`` and
``--transcripts`` with exit 2, so each exit-2 test also asserts the control's success, which
fails there: every test of this file fails on ``fbdacea``.

Planted bugs of the S9 contract (section 9) caught here:

- 16 "a file is written on exit 1": ``test_exit_1_writes_nothing``.
- 17 "``--transcripts`` is accepted without ``--digest``":
  ``test_transcripts_without_digest_is_exit_2``.

Choice where the contract is open: with no session file read, the waits and findings still come
from the PRs, and the header ends with the not-found sentence in place of the Read line.

Run from the repository root:
python -m unittest discover -s troy-mode/flow/tests -p test_retro_digest_exits.py -v
"""

import unittest

from digest_helpers import (
    KINDS, NOT_FOUND, SECTIONS, SENTENCE, STEPS, clock, empty_config, gh_fakes, gh_findings,
    gh_waits, header_lines, listed, norm, read_digest, release_times, retro_dir, run_retro,
    section_lines,
)
from flow_helpers import FlowCase, Project, new_dir, parallel, same_path, write_file


class ExitTests(FlowCase):
    """No transcript, and every way ``retro --digest`` stops (module docstring)."""

    @classmethod
    def setUpClass(cls):
        """Clones R and U, and runs the seven cases side by side."""
        cls.r, cls.u = Project(STEPS), Project(STEPS)
        cls.r1, cls.r3 = release_times(cls.r)
        cls.config = empty_config()
        write_file(retro_dir(cls.u).parent, "retro", "not a folder\n")
        named = new_dir("digest-named")
        plain = new_dir("digest-plain")
        cases = {
            "control": (cls.r, "v0.2.0", ("--digest",), {}),
            "no release": (cls.r, "v0.3.0", ("--digest",), {}),
            "bad tag": (cls.r, "v0.2", ("--digest",), {}),
            "transcripts alone": (cls.r, "v0.1.0", (), {"transcripts": [named]}),
            "gh fails": (cls.r, "v0.1.0", ("--digest",), {"fail": True}),
            "no repository": (cls.r, "v0.1.0", ("--digest",), {"repo": plain}),
            "unwritable": (cls.u, "v0.2.0", ("--digest",), {}),
        }

        def run(case):
            project, tag, options, extra = case
            fakes = gh_fakes(project, fail=extra.pop("fail", False))
            return run_retro(project, tag, *options, fakes=fakes, config=cls.config, **extra)
        cls.outs = dict(zip(cases, parallel(run, list(cases.values()))))

    def control(self) -> dict:
        """The control's ``digest``, which must be there, with exit code 0."""
        report = self.report_of(self.outs["control"], 0, "retro")
        self.assertIsInstance(report.get("digest"), dict, self.outs["control"].describe())
        return report["digest"]

    def files(self, tag: str) -> list:
        """The digest and report files of a tag in clone R that exist."""
        return [p for p in (retro_dir(self.r) / f"{tag}.md", retro_dir(self.r) / f"{tag}.json")
                if p.exists()]

    def assert_stopped(self, name: str, tag: str) -> None:
        """A case ends with exit 2 and writes no file of its tag; the control succeeded."""
        self.control()
        self.assert_exit(self.outs[name], 2)
        self.assertEqual(self.files(tag), [], self.outs[name].describe())

    def test_no_transcript_found(self):
        """Exit 0 with ``found`` false, no session and no role run, and both files written:
        the header ends with the not-found sentence, the waits and findings come from the
        PRs, and the other sections say ``None.``."""
        digest = self.control()
        self.assertEqual((digest["found"], digest["sessions"], digest["role_runs"],
                          digest["left_out"]), (False, 0, 0, 0))
        self.assertEqual(digest["lines"], dict(zip(KINDS, (0, 0, 0, 3, 0, 0, 4))))
        self.assertTrue(same_path(digest["path"], retro_dir(self.r) / "v0.2.0.md"))
        self.assertTrue(same_path(digest["report_path"], retro_dir(self.r) / "v0.2.0.json"))
        _, text = read_digest(digest["path"])
        self.assertEqual(digest["chars"], len(text))
        self.assertEqual(header_lines(text), [
            "# Sessions of v0.2.0", SENTENCE.format(start=clock(self.r1), end=clock(self.r3)),
            NOT_FOUND])
        sections = section_lines(text)
        self.assertEqual(list(sections), list(SECTIONS))
        for name in SECTIONS:
            with self.subTest(section=name):
                if name == "Waits for Troy":
                    self.assertEqual(listed(text, name), [norm(x) for x in gh_waits(self.r1)])
                elif name == "Review findings":
                    self.assertEqual(listed(text, name),
                                     [norm(x) for x in gh_findings(self.r1)])
                else:
                    self.assertEqual(sections[name], ["None."])
        self.assertTrue((retro_dir(self.r) / "v0.2.0.json").is_file())

    def test_exit_1_writes_nothing(self):
        """Planted bug 16 "a file is written on exit 1": v0.3.0 has no release commit, exit 1,
        and neither ``v0.3.0.md`` nor ``v0.3.0.json`` exists."""
        self.control()
        self.assert_exit(self.outs["no release"], 1)
        self.assertEqual(self.files("v0.3.0"), [])

    def test_bad_tag_is_exit_2(self):
        """A tag that is not ``vMAJOR.MINOR.PATCH``: exit 2, nothing written."""
        self.assert_stopped("bad tag", "v0.2")

    def test_transcripts_without_digest_is_exit_2(self):
        """Planted bug 17: ``--transcripts`` without ``--digest`` is a usage error, exit 2."""
        self.assert_stopped("transcripts alone", "v0.1.0")

    def test_gh_failure_is_exit_2(self):
        """A gh failure: exit 2, nothing written."""
        self.assert_stopped("gh fails", "v0.1.0")

    def test_no_repository_is_exit_2(self):
        """``--repo`` names a folder that is no git repository: exit 2."""
        self.assert_stopped("no repository", "v0.1.0")

    def test_unwritable_file_is_exit_2(self):
        """``troy-mode/retro`` is a file, so the digest cannot be written: exit 2, and the
        file is left as it was."""
        self.control()
        self.assert_exit(self.outs["unwritable"], 2)
        path = retro_dir(self.u)
        self.assertTrue(path.is_file())
        self.assertEqual(path.read_bytes(), b"not a folder\n")


if __name__ == "__main__":
    unittest.main()
