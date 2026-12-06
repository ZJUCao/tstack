"""Shared helpers for the language pack tests (F03 design 8 to 10, F06 design 5.6 and 8).

They read the subset of workflow YAML the packs use, run build_sample.py as
CI runs it, run a workflow step's script with bash, and give access to
troy-check's config parser.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import Callable

DEV = Path(__file__).resolve().parents[1]
TROY_MODE = DEV.parent
REPO = TROY_MODE.parent
BUILD = DEV / "build_sample.py"
WORKFLOWS = REPO / ".github" / "workflows"
SAMPLE_ONLY_STEPS = ("Build the sample", "Compare with the expected results")
PINNED = re.compile(r"^[\w.-]+/[\w.-]+@[0-9a-f]{40}$")
_USES = re.compile(r"^\s*(?:- )?uses: (\S+)(.*)$")
LOOK_FOR_CODE = "Look for code"
CODE_GUARD = "steps.code.outputs.found == 'true'"
SAMPLE_EMAIL = "sample@example.invalid"
_CACHES = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}

sys.path.insert(0, str(TROY_MODE / "checks"))
from troycheck.config import parse_config  # noqa: E402, F401  (re-exported)
from troycheck.globs import matches_any  # noqa: E402


def steps(path: Path) -> list[tuple[str, str]]:
    """Reads the (name, run) pairs of a workflow's run steps, in order.

    Handles the subset of YAML the workflows use: "- name:" starts a step,
    and run is one line or a "|" block.
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    found, name, index = [], None, 0
    while index < len(lines):
        line = lines[index]
        named = re.match(r"^\s*- name: (.+)$", line)
        if named or re.match(r"^\s*- uses: ", line):
            name = named.group(1) if named else None
        run = re.match(r"^(\s*)run: (.*)$", line)
        if run and name:
            body, indent = run.group(2), len(run.group(1))
            if body == "|":
                block = []
                while index + 1 < len(lines) and (
                        not lines[index + 1].strip()
                        or len(lines[index + 1]) - len(lines[index + 1].lstrip()) > indent):
                    index += 1
                    block.append(lines[index].strip())
                body = "\n".join(block).strip()
            found.append((name, body))
        index += 1
    return found


def uses(path: Path) -> list[tuple[str, str]]:
    """Lists every action a workflow uses, with the comment after it."""
    return [(m.group(1), m.group(2).strip())
            for line in path.read_text(encoding="utf-8").splitlines()
            if (m := _USES.match(line))]


def run_build(*args: str, github_env: Path | None = None) -> subprocess.CompletedProcess:
    """Runs build_sample.py with the given arguments.

    GITHUB_ENV is removed, so a test run in CI never writes to the job's
    environment, unless github_env names a file for it.
    """
    env = {k: v for k, v in os.environ.items() if k != "GITHUB_ENV"}
    if github_env is not None:
        env["GITHUB_ENV"] = str(github_env)
    return subprocess.run([sys.executable, str(BUILD), *args], capture_output=True,
                          text=True, encoding="utf-8", check=False, env=env)


def git(repo: Path, *args: str) -> str:
    """Runs a read-only git command in a built sample."""
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout.strip()


def git_bytes(repo: Path, *args: str) -> bytes:
    """Runs a read-only git command in a built sample and returns its raw output."""
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                          check=True).stdout


def step_blocks(path: Path) -> list[dict[str, str]]:
    """Reads every step under a workflow's "steps:" with its own top-level keys.

    Unlike steps(), it keeps the keys steps() ignores, such as id and if.
    Each step is a dict from each key written at the step's own level (name,
    id, if, uses, run, env, ...) to the rest of that line, plus "text", the
    step's lines joined.
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    blocks: list[dict[str, str]] = []
    index = 0
    while index < len(lines):
        header = re.match(r"^(\s*)steps:\s*$", lines[index])
        index += 1
        if not header:
            continue
        base, dash, current = len(header.group(1)), None, None
        while index < len(lines):
            line = lines[index]
            indent = len(line) - len(line.lstrip())
            if line.strip() and not line.lstrip().startswith("#") and indent <= base:
                break
            item = re.match(r"^(\s*)- ([\w-]+):\s?(.*)$", line)
            if item and (dash is None or len(item.group(1)) == dash):
                dash = len(item.group(1))
                current = {item.group(2): item.group(3).strip(), "text": line}
                blocks.append(current)
            elif current is not None:
                current["text"] += "\n" + line
                key = re.match(r"^(\s*)([\w-]+):\s?(.*)$", line)
                if key and dash is not None and len(key.group(1)) == dash + 2:
                    current.setdefault(key.group(2), key.group(3).strip())
            index += 1
    return blocks


def bash_path() -> str | None:
    """Finds a bash that runs scripts as a runner's does, or None.

    On Windows the bash on the PATH may be WSL's, so this takes Git for
    Windows' own bash, next to the git on the PATH.
    """
    if os.name != "nt":
        return shutil.which("bash")
    git_exe = shutil.which("git")
    if not git_exe:
        return None
    # git.exe sits in <Git>/cmd, <Git>/bin, or <Git>/mingw64/bin.
    for root in Path(git_exe).resolve().parents[:3]:
        for candidate in (root / "bin" / "bash.exe", root / "usr" / "bin" / "bash.exe"):
            if candidate.is_file():
                return str(candidate)
    return None


def run_step_script(script: str, files: dict[str, str], env: dict[str, str] | None = None,
                    base: dict[str, str] | None = None,
                    inspect: Callable[[Path], None] | None = None) -> tuple[list[str], str]:
    """Runs a step's bash script in a new git repository holding the given files.

    The files are committed, as a checked-out PR head is, with the bytes given
    (LF stays LF). GITHUB_OUTPUT and GITHUB_STEP_SUMMARY name files, and
    RUNNER_TEMP an empty folder, as on a runner. bash comes from bash_path();
    callers skip when it finds none.

    Args:
        script: The step's script.
        files: The PR head's files, path to text.
        env: More environment variables, set last.
        base: Files of a base commit, made first, with the head's files
            committed on top (step S6 contract 5). With it, BASE_SHA and
            HEAD_SHA name the two commits, as the pull_request event gives them.
        inspect: Called with the repository's folder after the script ran,
            before the folder is deleted.

    Returns:
        The lines the script wrote to GITHUB_OUTPUT, and the summary's text.

    Raises:
        AssertionError: The script exits with a code other than 0.
    """
    with tempfile.TemporaryDirectory(prefix="step-") as tmp:
        repo, output, summary = Path(tmp) / "repo", Path(tmp) / "output", Path(tmp) / "summary"
        runner_temp = Path(tmp) / "runner-temp"
        repo.mkdir()
        runner_temp.mkdir()
        output.write_bytes(b"")
        summary.write_bytes(b"")
        run_env = {k: v for k, v in os.environ.items() if not k.startswith(("GITHUB_", "GIT_"))}
        run_env.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                        "GIT_AUTHOR_NAME": "Step Test", "GIT_AUTHOR_EMAIL": SAMPLE_EMAIL,
                        "GIT_COMMITTER_NAME": "Step Test", "GIT_COMMITTER_EMAIL": SAMPLE_EMAIL})

        def commit(tree: dict[str, str], message: str) -> str:
            """Writes and commits files; returns the commit's ID."""
            for rel, text in tree.items():
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / rel).write_bytes(text.encode("utf-8"))
            for args in (["add", "-A"], ["commit", "-q", "--allow-empty", "-m", message]):
                subprocess.run(["git", *args], cwd=repo, env=run_env, check=True,
                               capture_output=True)
            return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, env=run_env,
                                  check=True, capture_output=True, text=True).stdout.strip()

        subprocess.run(["git", "init", "-q"], cwd=repo, env=run_env, check=True,
                       capture_output=True)
        shas = {}
        if base is None:
            commit({"README.md": "# Sample\n", **files}, "Head")
        else:
            shas["BASE_SHA"] = commit({"README.md": "# Sample\n", **base}, "Base")
            shas["HEAD_SHA"] = commit(files, "Head")
        (Path(tmp) / "step.sh").write_bytes((script + "\n").encode("utf-8"))
        run_env.update({"GITHUB_OUTPUT": output.as_posix(),
                        "GITHUB_STEP_SUMMARY": summary.as_posix(),
                        "RUNNER_TEMP": runner_temp.as_posix(), **shas, **(env or {})})
        proc = subprocess.run([bash_path() or "bash", "-eo", "pipefail",
                               (Path(tmp) / "step.sh").as_posix()],
                              cwd=repo, env=run_env, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise AssertionError(f"the step exited {proc.returncode}: {proc.stderr}")
        if inspect is not None:
            inspect(repo)
        return output.read_text(encoding="utf-8").splitlines(), summary.read_text("utf-8")


# Step S6 contract 5 (tstack #148, R27): the step that runs the tests with the
# model fix, and stand-ins for what its script calls, so a test runs it with bash.
MODEL_STEP = "Tests with the model fix"
RUN_TROY_CHECK = "Run troy-check code"
MODEL_JUNIT = "reports/model-junit.xml"
# troy_check.py in the base commit: it logs each call; model-fix writes the
# description's ```diff block to --out (LF), or, with FAKE_REFUSE=1, refuses as
# contract 2 says: it removes --out, writes the reason to stderr, and exits 1.
FAKE_CHECK = '''"""A stand-in for troy_check.py in the step tests."""
import os
import sys
from pathlib import Path


def option(name):
    """The value after an option, or None."""
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


with open(os.environ["FAKE_LOG"], "a", encoding="utf-8", newline="\\n") as log:
    log.write("troy_check " + " ".join(sys.argv[1:]) + "\\n")
if sys.argv[1:2] == ["model-fix"]:
    out = Path(option("--out"))
    if os.environ.get("FAKE_REFUSE") == "1":
        if out.exists():
            out.unlink()
        print("troy-check model-fix: tests/test_app.py is a test (tests)", file=sys.stderr)
        sys.exit(1)
    body = Path(option("--body-file")).read_text(encoding="utf-8").replace("\\r\\n", "\\n")
    start = body.index("```diff\\n") + len("```diff\\n")
    patch = body[start:body.index("\\n```", start) + 1]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(patch.encode("utf-8"))
    print(f"troy-check model-fix: wrote {out}")
sys.exit(0)
'''
# Shell stand-ins: each logs its call with the source file's text at that moment
# (FAKE_STATE), and the test runners write their report and fail, as failing
# tests do.
_STATE = 'echo "$(basename "$0") $* :: $(tr -d \'\\n\' < "$FAKE_STATE")" >> "$FAKE_LOG"\n'
_REPORT = ('if [ -n "$out" ]; then\n  mkdir -p "$(dirname "$out")"\n'
           '  echo "<testsuite source=\\"$(tr -d \'\\n\' < "$FAKE_STATE")\\"/>" > "$out"\nfi\n')
STUBS = {
    "pytest": ("#!/bin/sh\nout=\nfor arg in \"$@\"; do\n  case \"$arg\" in --junitxml=*) "
               "out=${arg#--junitxml=} ;; esac\ndone\n" + _STATE + _REPORT + "exit 1\n"),
    "ctest": ("#!/bin/sh\nout=\nprev=\nfor arg in \"$@\"; do\n  if [ \"$prev\" = --output-junit ]; "
              "then out=$arg; fi\n  prev=$arg\ndone\n" + _STATE + _REPORT + "exit 8\n"),
    "cmake": "#!/bin/sh\n" + _STATE + "exit 0\n",
}


def run_with_stubs(script: str, source: tuple[str, str], env: dict[str, str],
                   head: dict[str, str] | None = None) -> dict:
    """Runs a step's script on a base commit with FAKE_CHECK and a source file.

    The PATH starts with stand-ins for python (this Python), pytest, cmake,
    and ctest; RUNNER_TEMP is empty; BASE_SHA is the base commit and HEAD_SHA
    a head commit on top of it.

    Args:
        script: The step's script.
        source: ``(path, text)`` of the source file that the model fix changes.
        env: More variables, such as PR_TITLE, PR_BODY, and FAKE_REFUSE.
        head: Files the head commit adds.

    Returns:
        ``log``: the logged calls, in order; ``report``: the text of
        reports/model-junit.xml, or None; ``source``: the source file's text
        after the run; ``changed``: ``git status --porcelain`` lines of
        tracked files.

    Raises:
        AssertionError: The script exits with a code other than 0.
    """
    with tempfile.TemporaryDirectory(prefix="stubs-") as folder:
        stubs = Path(folder)
        log = stubs / "log.txt"
        log.write_bytes(b"")
        python = Path(sys.executable).as_posix()
        for name, text in {**STUBS, "python": f'#!/bin/sh\nexec "{python}" "$@"\n'}.items():
            (stubs / name).write_bytes(text.encode("utf-8"))
            os.chmod(stubs / name, 0o755)
        found: dict = {}

        def inspect(repo: Path) -> None:
            """Reads the report, the source file, and the tracked changes."""
            report = repo / MODEL_JUNIT
            found["report"] = report.read_text("utf-8") if report.exists() else None
            found["source"] = (repo / source[0]).read_bytes().decode("utf-8")
            status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                                    cwd=repo, capture_output=True, text=True, check=True)
            found["changed"] = status.stdout.splitlines()

        run_step_script(script, head or {}, base={".troy-mode/checks/troy_check.py": FAKE_CHECK,
                                                   source[0]: source[1]},
                        env={"PATH": str(stubs) + os.pathsep + os.environ.get("PATH", ""),
                             "FAKE_LOG": log.as_posix(), "FAKE_STATE": source[0], **env},
                        inspect=inspect)
        found["log"] = log.read_text("utf-8").splitlines()
        return found


def diff_patch(path: str, old: str, new: str) -> str:
    """A one-line git patch of a file from the project's root (LF)."""
    return (f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -1 +1 @@\n"
            f"-{old}\n+{new}\n")


def model_fix_body(patch: str) -> str:
    """A bug PR's description whose ``## Model fix`` section holds the patch in one ```diff
    block (step S6 contract 5)."""
    return ("## Why\n\nB1 splits words at a curly apostrophe.\n\n## What\n\nThe test of B1.\n\n"
            "## Checks\n\nRan the tests.\n\n## Model fix\n\n```diff\n" + patch
            + "```\n\n## Soft-limit reason\n\nNone\n")


def lf_bytes(data: bytes) -> bytes:
    """Replaces CRLF with LF."""
    return data.replace(b"\r\n", b"\n")


def sha256_lf(data: bytes) -> str:
    """The install record's hash: SHA-256 of the bytes with CRLF made LF."""
    return hashlib.sha256(lf_bytes(data)).hexdigest()


def tree_paths(folder: Path) -> list[str]:
    """Every file under a folder, by relative path with "/", without caches, sorted."""
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*")
                  if p.is_file() and not _CACHES & set(p.relative_to(folder).parts)
                  and p.suffix != ".pyc")


def setup_paths() -> list[str]:
    """Every path troy-init's setup commits, without the git-ignored progress file."""
    skipped = ("workflow.yml", "config.default.toml")
    checks = [f".troy-mode/checks/{rel}" for rel in tree_paths(TROY_MODE / "checks")
              if rel not in skipped and not rel.startswith("tests/")]
    templates = [f".troy-mode/templates/{rel}" for rel in tree_paths(TROY_MODE / "templates")]
    return sorted([*checks, *templates, ".troy-mode/config.toml", ".troy-mode/install.toml",
                   "docs/rules.md", "docs/rules.zh-CN.md", ".github/pull_request_template.md",
                   ".github/workflows/troy-mode.yml", ".gitignore"])


def pack_patterns() -> dict[str, set[str]]:
    """Every pack's [paths] patterns by list name, plus the D49 header in config."""
    patterns: dict[str, set[str]] = {}
    for path in sorted((TROY_MODE / "lang").glob("*/config.toml")):
        for key, values in tomllib.loads(path.read_text("utf-8")).get("paths", {}).items():
            patterns.setdefault(key, set()).update(values)
    patterns.setdefault("config", set()).add("include/troy/not_implemented.h")
    return patterns


def pack_workflow(lang: str) -> str:
    """F02's workflow followed by a pack's job, as troy-init joins them."""
    first = (TROY_MODE / "checks" / "workflow.yml").read_text("utf-8").replace("\r\n", "\n")
    job = (TROY_MODE / "lang" / lang / "workflow-job.yml").read_text("utf-8")
    return first.rstrip("\n") + "\n\n" + job.replace("\r\n", "\n")


def env_of(block: dict[str, str]) -> dict[str, str]:
    """The ``env:`` entries of a step block from step_blocks(), name to value."""
    lines = block["text"].splitlines()
    found: dict[str, str] = {}
    start = next((i for i, line in enumerate(lines) if line.strip() == "env:"), None)
    if start is None:
        return found
    indent = len(lines[start]) - len(lines[start].lstrip())
    for line in lines[start + 1:]:
        if line.strip() and len(line) - len(line.lstrip()) <= indent:
            break
        entry = re.match(r"^\s*([A-Z_]+):\s*(.*)$", line)
        if entry:
            found[entry.group(1)] = entry.group(2).strip()
    return found


def diff_block_of(body: str) -> str:
    """The text of the first ```diff block of a description, without its fences."""
    lines = body.replace("\r\n", "\n").split("\n")
    start = next(i for i, line in enumerate(lines) if line.rstrip() == "```diff")
    end = next(i for i in range(start + 1, len(lines)) if lines[i].rstrip() == "```")
    return "\n".join(lines[start + 1:end]) + "\n"


def section_of(body: str, heading: str) -> list[str]:
    """The lines of a description's ``## `` section after its heading, up to the next one."""
    lines = body.replace("\r\n", "\n").split("\n")
    starts = [i for i, line in enumerate(lines) if line.rstrip() == heading]
    if len(starts) != 1:
        return []
    found = []
    for line in lines[starts[0] + 1:]:
        if line.startswith("## "):
            break
        found.append(line)
    return found


PR_EVENT = {"BASE_SHA": "${{ github.event.pull_request.base.sha }}",
            "HEAD_SHA": "${{ github.event.pull_request.head.sha }}",
            "PR_TITLE": "${{ github.event.pull_request.title }}",
            "PR_BODY": "${{ github.event.pull_request.body }}"}
BUG_TITLE = "[B1 A/B test] Split words at a curly apostrophe"
OTHER_TITLES = ("[F01 4/6 tests] Count words in a text", "[F01 5/6 impl] Count words in a text",
                "[B1 B/B fix] Split words at a curly apostrophe",
                "[B1 test-fix] Fix the test of B1", "[docs] Explain the A/B test titles")
_APPLY = re.compile(r"git apply (?!-R)")
_MODEL_FIX_CALL = re.compile(r'troy_check\.py"? model-fix\b')


class ModelStepChecks:
    """The pack's step ``Tests with the model fix`` and the ``--model-junit`` part of ``Run
    troy-check code`` (step S6 contract 5; tstack #148). Mixed into each pack's tests.

    A pack's test class sets:
        JOB: The pack's workflow-job.yml.
        BEFORE: The step right before the model step.
        COMMANDS: The commands of the script after ``git apply``, in the order they run;
            the last runs the tests into reports/model-junit.xml.
        SOURCE: ``(path, text)`` of a source file for the bash runs; its text holds a 1.
        RUNNERS: The stand-ins whose logged calls must see the fixed source.
    """

    JOB: Path
    BEFORE: str
    COMMANDS: tuple[str, ...]
    SOURCE: tuple[str, str]
    RUNNERS: tuple[str, ...]

    # ------------------------------------------------------------ readers

    def blocks(self) -> list[dict[str, str]]:
        """The job's steps."""
        return step_blocks(self.JOB)

    def model_block(self) -> dict[str, str]:
        """The model step's block, or a failure when the job has none."""
        found = [block for block in self.blocks() if block.get("name") == MODEL_STEP]
        if len(found) != 1:
            self.fail(f"{len(found)} steps named {MODEL_STEP!r} in {self.JOB.name}")
        return found[0]

    def script(self, name: str = MODEL_STEP) -> str:
        """A step's script, or a failure when the job has no such step."""
        found = dict(steps(self.JOB)).get(name)
        if found is None:
            self.fail(f"no step {name!r} with a script in {self.JOB.name}")
        return found

    def fixed(self) -> str:
        """The source file's text with the model fix: its 1 made 2."""
        return self.SOURCE[1].replace("1", "2")

    def patch(self, old: str | None = None) -> str:
        """The model fix of the source file, or, with ``old``, a patch that does not apply."""
        path, text = self.SOURCE
        return diff_patch(path, (old or text).rstrip("\n"), self.fixed().rstrip("\n"))

    def run_model(self, title: str, body: str, refuse: bool = False) -> dict:
        """Runs the model step's script with the stand-ins."""
        return run_with_stubs(self.script(), self.SOURCE,
                              {"PR_TITLE": title, "PR_BODY": body,
                               "FAKE_REFUSE": "1" if refuse else "0"})

    @staticmethod
    def calls(log: list[str], name: str) -> list[int]:
        """The indexes of the logged calls of one stand-in, or of troy_check's model-fix."""
        if name == "model-fix":
            return [i for i, line in enumerate(log) if line.startswith("troy_check model-fix")]
        return [i for i, line in enumerate(log) if line.startswith(name + " ")]

    def skip_without_bash(self) -> None:
        """Skips a run when no bash runs like a runner's."""
        if bash_path() is None:
            self.skipTest("no bash that runs like a runner's")

    # ------------------------------------------------------------ the step's text

    def test_model_step_comes_right_before_run_troy_check(self) -> None:
        """The step follows the contract's step and comes right before Run troy-check code."""
        names = [block.get("name") for block in self.blocks()]
        self.assertIn(MODEL_STEP, names)
        at = names.index(MODEL_STEP)
        self.assertEqual(self.BEFORE, names[at - 1], names)
        self.assertEqual(RUN_TROY_CHECK, names[at + 1], names)

    def test_model_step_runs_only_with_code(self) -> None:
        """The step has the code guard, as every step after Look for code."""
        self.assertEqual(CODE_GUARD, self.model_block().get("if"))

    def test_model_step_reads_the_pr_from_its_env(self) -> None:
        """Its env holds BASE_SHA, HEAD_SHA, PR_TITLE, and PR_BODY from the pull_request
        event, and its script holds no workflow expression."""
        env = env_of(self.model_block())
        for name, value in PR_EVENT.items():
            with self.subTest(variable=name):
                self.assertEqual(value, env.get(name), env)
        self.assertNotIn("${{", self.script())

    def test_model_step_script_runs_its_parts_in_order(self) -> None:
        """The title's test (A/B test), troy_check.py model-fix with the base, the description
        file, and the patch file, git apply, the tests, and git apply -R, in that order."""
        script = self.script()
        for text in ("A/B test", "$PR_TITLE", "$PR_BODY", "git apply -R"):
            self.assertIn(text, script)
        call = _MODEL_FIX_CALL.search(script)
        apply = _APPLY.search(script)
        self.assertIsNotNone(call, script)
        self.assertIsNotNone(apply, script)
        for option in ('--base "$BASE_SHA"', "--body-file", "--out"):
            self.assertIn(option, script[call.start():apply.start()])
        places = [script.index("A/B test"), call.start(), apply.start()]
        start = apply.start()
        for command in self.COMMANDS:
            self.assertIn(command, script[start:], script)
            start = script.index(command, start)
            places.append(start)
        places.append(script.rindex("git apply -R"))
        self.assertEqual(sorted(places), places, script)

    def test_model_tests_ignore_their_exit_code(self) -> None:
        """The run into reports/model-junit.xml ends with ``|| true``, and the script has no
        exit."""
        script = self.script()
        lines = [line for line in script.splitlines() if self.COMMANDS[-1] in line]
        self.assertEqual(1, len(lines), script)
        self.assertTrue(lines[0].rstrip().endswith("|| true"), lines[0])
        self.assertNotRegex(script, r"(?m)^\s*exit\b")

    def test_run_troy_check_passes_the_model_report_when_it_exists(self) -> None:
        """Run troy-check code tests for reports/model-junit.xml and passes --model-junit."""
        script = self.script(RUN_TROY_CHECK)
        self.assertIn(f"[ -f {MODEL_JUNIT} ]", script)
        self.assertIn(f"--model-junit {MODEL_JUNIT}", script)

    # ------------------------------------------------------------ bash runs

    def test_bug_pr_runs_the_tests_with_the_fix_and_reverses_it(self) -> None:
        """Planted bug "the patch applied but not reversed": for a bug's PR A, model-fix runs
        with the base, the tests run on the fixed source into reports/model-junit.xml, and the
        source is as committed again afterwards."""
        self.skip_without_bash()
        out = self.run_model(BUG_TITLE, model_fix_body(self.patch()))
        log = out["log"]
        fixes = self.calls(log, "model-fix")
        self.assertEqual(1, len(fixes), log)
        self.assertRegex(log[fixes[0]], r" --base [0-9a-f]{40}\b")
        for runner in self.RUNNERS:
            with self.subTest(runner=runner):
                found = self.calls(log, runner)
                self.assertTrue(found, log)
                self.assertLess(fixes[0], found[0], log)
                for index in found:
                    self.assertTrue(log[index].endswith(":: " + self.fixed().rstrip("\n")),
                                    log[index])
        self.assertIsNotNone(out["report"], log)
        self.assertIn(self.fixed().rstrip("\n"), out["report"])
        self.assertEqual(self.SOURCE[1], out["source"])
        self.assertEqual([], out["changed"])

    def test_other_titles_run_nothing(self) -> None:
        """A feature's PR, a bug's PR B or test fix, and a [docs] PR: no call, no report."""
        self.skip_without_bash()
        for title in OTHER_TITLES:
            with self.subTest(title=title):
                out = self.run_model(title, model_fix_body(self.patch()))
                self.assertEqual([], out["log"])
                self.assertIsNone(out["report"])
                self.assertEqual(self.SOURCE[1], out["source"])

    def test_refused_patch_writes_no_report(self) -> None:
        """model-fix refuses the patch (exit 1): no test runs, no report, the step passes."""
        self.skip_without_bash()
        out = self.run_model(BUG_TITLE, model_fix_body(self.patch()), refuse=True)
        self.assertEqual(1, len(self.calls(out["log"], "model-fix")), out["log"])
        for runner in self.RUNNERS:
            self.assertEqual([], self.calls(out["log"], runner), out["log"])
        self.assertIsNone(out["report"])
        self.assertEqual(self.SOURCE[1], out["source"])
        self.assertEqual([], out["changed"])

    def test_patch_that_does_not_apply_writes_no_report(self) -> None:
        """A patch that git apply refuses: no test runs, no report, the source unchanged, and
        the step passes."""
        self.skip_without_bash()
        out = self.run_model(BUG_TITLE, model_fix_body(self.patch(old="something else\n")))
        self.assertEqual(1, len(self.calls(out["log"], "model-fix")), out["log"])
        for runner in self.RUNNERS:
            self.assertEqual([], self.calls(out["log"], runner), out["log"])
        self.assertIsNone(out["report"])
        self.assertEqual(self.SOURCE[1], out["source"])
        self.assertEqual([], out["changed"])

    def test_run_troy_check_passes_model_junit_only_with_the_report(self) -> None:
        """Run with bash: troy-check code gets --model-junit reports/model-junit.xml when the
        file exists, and no --model-junit without it."""
        self.skip_without_bash()
        for has_report in (True, False):
            with self.subTest(report=has_report):
                head = {MODEL_JUNIT: "<testsuite/>\n"} if has_report else {}
                out = run_with_stubs(self.script(RUN_TROY_CHECK), self.SOURCE,
                                     {"PR_TITLE": BUG_TITLE,
                                      "PR_BODY": model_fix_body(self.patch())}, head)
                codes = [line for line in out["log"] if line.startswith("troy_check code ")]
                self.assertEqual(1, len(codes), out["log"])
                self.assertEqual(has_report, f"--model-junit {MODEL_JUNIT}" in codes[0],
                                 codes[0])


_DIFF_PATHS = re.compile(r"^diff --git a/(\S+) b/(\S+)$", re.MULTILINE)


class SampleBugChecks:
    """A sample's bug PR, its CI workflow, and the pack's READMEs (step S6 contracts 5 and 6;
    tstack #148). Mixed into each pack's tests; setUpClass builds the bug PR once.

    A pack's test class sets:
        LANG: The pack, ``python`` or ``cpp``.
        SAMPLE_WORKFLOW: The sample's workflow.
    """

    LANG: str
    SAMPLE_WORKFLOW: Path

    @classmethod
    def setUpClass(cls) -> None:
        """Reads sample.toml and builds the bug PR of the sample."""
        cls.sample = tomllib.loads((TROY_MODE / "samples" / cls.LANG / "sample.toml")
                                   .read_text(encoding="utf-8"))
        cls._tmp = tempfile.TemporaryDirectory(prefix="sample-bug-")
        cls.repo = Path(cls._tmp.name) / "repo"
        cls.proc = run_build("build", cls.LANG, "--pr", "bug", "--out", str(cls.repo))

    @classmethod
    def tearDownClass(cls) -> None:
        """Deletes the built repository."""
        cls._tmp.cleanup()

    def folder(self) -> Path:
        """The sample's folder."""
        return TROY_MODE / "samples" / self.LANG

    def bug_commit(self) -> dict:
        """sample.toml's commit of PR bug, which must be the last."""
        commits = self.sample["commits"]
        bugs = [commit for commit in commits if commit.get("pr") == "bug"]
        self.assertEqual(1, len(bugs), "sample.toml has no single commit of PR bug")
        self.assertIs(commits[-1], bugs[0], "the bug PR's commit is not the last")
        return bugs[0]

    def values(self) -> dict:
        """build's values for the bug PR, after checking that it built."""
        self.assertEqual(0, self.proc.returncode, self.proc.stderr)
        return json.loads(self.proc.stdout)

    def body_text(self) -> str:
        """The bug commit's body file, with CRLF made LF."""
        path = (self.folder() / self.bug_commit()["body"]).resolve()
        self.assertTrue(path.is_relative_to(self.folder().resolve()), path)
        self.assertTrue(path.is_file(), path)
        return path.read_bytes().decode("utf-8").replace("\r\n", "\n")

    def bug_test_texts(self) -> dict[str, str]:
        """The test files that the bug PR changes, path to text in the PR's head."""
        self.values()
        paths = git(self.repo, "diff", "--name-only", "main", "pr").splitlines()
        return {path: lf_bytes(git_bytes(self.repo, "show", f"pr:{path}")).decode("utf-8")
                for path in paths}

    # ------------------------------------------------------------ sample.toml

    def test_sample_ends_with_the_bug_pr(self) -> None:
        """The last commit is PR bug: a bug's test title, stages/6-bug-test, a body file in the
        sample, and R27 and R09 expected to pass."""
        commit = self.bug_commit()
        self.assertRegex(commit["title"], r"^\[B1 A/B test\] \S")
        self.assertEqual("stages/6-bug-test", commit["folder"])
        self.assertTrue((self.folder() / commit["folder"]).is_dir())
        self.body_text()
        self.assertEqual("pass", commit["expected"].get("R27"), commit["expected"])
        self.assertEqual("pass", commit["expected"].get("R09"), commit["expected"])
        self.assertNotIn("no_code", commit)

    def test_tests_and_impl_expect_r27_to_skip(self) -> None:
        """The tests and impl PRs are no bug's PR A: R27 skips."""
        for pr in ("tests", "impl"):
            with self.subTest(pr=pr):
                commit = next(c for c in self.sample["commits"] if c.get("pr") == pr)
                self.assertEqual("skip", commit["expected"].get("R27"), commit["expected"])

    # ------------------------------------------------------------ the workflow

    def test_sample_runs_the_packs_model_step(self) -> None:
        """The sample runs the pack's model step with the same script, and no step reads the
        pull_request event: build_sample.py gives the PR's values."""
        pack = dict(steps(TROY_MODE / "lang" / self.LANG / "workflow-job.yml"))
        sample = dict(steps(self.SAMPLE_WORKFLOW))
        self.assertIn(MODEL_STEP, pack)
        self.assertEqual(pack[MODEL_STEP], sample.get(MODEL_STEP))
        self.assertNotIn("github.event.pull_request", self.SAMPLE_WORKFLOW.read_text("utf-8"))

    def test_sample_compare_passes_the_model_report_when_it_exists(self) -> None:
        """Compare with the expected results passes --model-junit when the report exists."""
        compare = next(block for block in step_blocks(self.SAMPLE_WORKFLOW)
                       if block.get("name") == "Compare with the expected results")
        self.assertIn(f"[ -f {MODEL_JUNIT} ]", compare["text"])
        self.assertIn(f"--model-junit {MODEL_JUNIT}", compare["text"])

    def test_readmes_name_the_step_and_r27(self) -> None:
        """Both of the pack's READMEs name the step Tests with the model fix and R27."""
        for name in ("README.md", "README.zh-CN.md"):
            with self.subTest(readme=name):
                text = (TROY_MODE / "lang" / self.LANG / name).read_text(encoding="utf-8")
                self.assertIn(MODEL_STEP, text)
                self.assertIn("R27", text)

    # ------------------------------------------------------------ the built bug PR

    def test_bug_pr_title_and_body(self) -> None:
        """build gives the bug PR's title and its body file's text: a ## Model fix section
        with one ```diff block."""
        values = self.values()
        self.assertEqual(self.bug_commit()["title"], values["PR_TITLE"])
        self.assertRegex(values["PR_TITLE"], r"^\[B1 A/B test\] ")
        body = values["PR_BODY"].replace("\r\n", "\n")
        self.assertEqual(self.body_text(), body)
        section = section_of(body, "## Model fix")
        self.assertTrue(section, body)
        self.assertEqual(1, sum(line.rstrip() == "```diff" for line in section), section)

    def test_bug_pr_changes_only_test_files(self) -> None:
        """The bug PR's diff against main changes test files only, by the built config."""
        paths = list(self.bug_test_texts())
        self.assertTrue(paths)
        config = parse_config((self.repo / ".troy-mode" / "config.toml").read_text("utf-8"))
        for path in paths:
            with self.subTest(path=path):
                self.assertTrue(matches_any(path, config.paths["tests"]), path)

    def test_model_fix_command_accepts_the_body(self) -> None:
        """troy_check.py model-fix on the body exits 0; git apply --check takes the written
        patch in the built repository; the patch changes only files under src/."""
        body = self.values()["PR_BODY"]
        with tempfile.TemporaryDirectory(prefix="model-fix-") as tmp:
            body_file, out = Path(tmp) / "body.md", Path(tmp) / "model-fix.patch"
            body_file.write_bytes(body.encode("utf-8"))
            proc = subprocess.run([sys.executable, str(self.repo / ".troy-mode" / "checks"
                                                       / "troy_check.py"), "model-fix",
                                   "--base", "main", "--body-file", str(body_file),
                                   "--out", str(out)],
                                  cwd=self.repo, capture_output=True, text=True,
                                  encoding="utf-8", check=False)
            self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
            self.assertTrue(out.is_file())
            check = subprocess.run(["git", "-C", str(self.repo), "apply", "--check", str(out)],
                                   capture_output=True, text=True, check=False)
            self.assertEqual(0, check.returncode, check.stderr)
            paths = [p for pair in _DIFF_PATHS.findall(out.read_text("utf-8")) for p in pair]
        self.assertTrue(paths)
        for path in paths:
            self.assertTrue(path.startswith("src/"), path)


def apply_patch(repo: Path, patch: str, reverse: bool = False) -> subprocess.CompletedProcess:
    """Runs git apply (or git apply -R) on a patch's text in a built sample."""
    with tempfile.TemporaryDirectory(prefix="patch-") as tmp:
        path = Path(tmp) / "fix.patch"
        path.write_bytes(patch.encode("utf-8"))
        return subprocess.run(["git", "-C", str(repo), "apply", *(["-R"] if reverse else []),
                               str(path)], capture_output=True, text=True, check=False)
