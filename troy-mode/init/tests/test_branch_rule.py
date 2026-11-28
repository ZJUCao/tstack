"""Branch rule group (F06 design 3.2 and 4.7): ``troy_init.py branch-rule`` and its body files.

``branch-rule`` reads two answers of GitHub that the skill saved to files,
``--rules`` (GET repos/<o>/<r>/rules/branches/main) and ``--rulesets``
(GET repos/<o>/<r>/rulesets), and says which rulesets the skill should add:
R21's, ``R21: main only through PRs``, and the check's, ``troy-mode checks
must pass``, in that order. It changes nothing, needs no git repository, and
calls no one. The engine runs in this process through ``troyinit.cli.main``,
with the shared fake plugin as its plugin root, so each body path must lie in
the plugin root it was given. The body files are read from tstack itself.
"""

import contextlib
import io
import json
import os
import socket
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Optional
from unittest import mock

from init_helpers import PLUGIN_ROOT, PROJECT, SCRATCH, Outcome, new_dir, shared_plugin

ENGINE_DIR = PLUGIN_ROOT / "troy-mode/init"
RULESETS_REL = "troy-mode/init/rulesets"
R21_NAME = "R21: main only through PRs"
CHECKS_NAME = "troy-mode checks must pass"
CHECK_CONTEXT = "troy-mode checks"
R21_BODY = "r21.json"
CHECKS_BODY = "checks.json"
R21_TYPES = ("deletion", "non_fast_forward", "pull_request")
DEFAULT_BRANCH = {"include": ["~DEFAULT_BRANCH"], "exclude": []}
PR_FLAGS = ("dismiss_stale_reviews_on_push", "require_code_owner_review",
            "require_last_push_approval", "required_review_thread_resolution")
REPORT_KEYS = {"command", "r21", "checks", "existing", "add", "held"}
NOT_FOUND = {"message": "Not Found", "documentation_url": "https://docs.github.com/rest",
             "status": "404"}
_NO_PARAMETERS = object()


def engine_main():
    """Imports troyinit.cli.main from tstack's engine folder and returns it."""
    sys.path.insert(0, str(ENGINE_DIR))
    try:
        from troyinit.cli import main
    finally:
        sys.path.remove(str(ENGINE_DIR))
    return main


def run_engine(argv: list, plugin_root: Path) -> Outcome:
    """Runs the engine in this process and captures its exit code and output.

    argparse's exit on bad options becomes the exit code. With --json, the
    report is the parsed standard output, or None when it is not JSON.
    """
    argv = [str(arg) for arg in argv]
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        try:
            code = engine_main()(argv, plugin_root)
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    report = None
    if "--json" in argv:
        try:
            report = json.loads(stdout.getvalue())
        except ValueError:
            report = None
    return Outcome(code, stdout.getvalue(), stderr.getvalue(), report)


def rule(rule_type: str, ruleset_id: int, parameters=_NO_PARAMETERS) -> dict:
    """One rule in force, as GET rules/branches/main lists it."""
    item = {"type": rule_type, "ruleset_source_type": "Repository",
            "ruleset_source": f"owner/{PROJECT}", "ruleset_id": ruleset_id}
    if parameters is not _NO_PARAMETERS:
        item["parameters"] = parameters
    return item


def pull_request_rule(ruleset_id: int) -> dict:
    """A pull_request rule with the parameters GitHub fills in."""
    return rule("pull_request", ruleset_id, {
        "required_approving_review_count": 0, "dismiss_stale_reviews_on_push": False,
        "require_code_owner_review": False, "require_last_push_approval": False,
        "required_review_thread_resolution": False,
        "automatic_copilot_code_review_enabled": False,
        "allowed_merge_methods": ["merge", "squash", "rebase"]})


def r21_rules(ruleset_id: int, without: Optional[str] = None) -> list:
    """R21's three rules from one ruleset, optionally without one of them."""
    rules = [rule("deletion", ruleset_id), rule("non_fast_forward", ruleset_id),
             pull_request_rule(ruleset_id)]
    return [item for item in rules if item["type"] != without]


def status_rule(ruleset_id: int, *contexts: str) -> dict:
    """A required_status_checks rule in force that lists the given contexts."""
    return rule("required_status_checks", ruleset_id, {
        "strict_required_status_checks_policy": False, "do_not_enforce_on_create": False,
        "required_status_checks": [{"context": context, "integration_id": 15368}
                                   for context in contexts]})


def ruleset(ruleset_id: int, name: str, enforcement: str) -> dict:
    """One ruleset, as GET repos/<o>/<r>/rulesets lists it."""
    url = f"https://api.github.com/repos/owner/{PROJECT}/rulesets/{ruleset_id}"
    return {"id": ruleset_id, "name": name, "target": "branch", "source_type": "Repository",
            "source": f"owner/{PROJECT}", "enforcement": enforcement,
            "node_id": f"RRS_{ruleset_id}",
            "_links": {"self": {"href": url},
                       "html": {"href": f"https://github.com/owner/{PROJECT}/rules/{ruleset_id}"}},
            "created_at": "2026-11-06T10:00:00.000+08:00",
            "updated_at": "2026-11-06T10:00:00.000+08:00"}


def write_answer(content: str) -> Path:
    """Writes a saved answer of GitHub to a new file and returns its path."""
    path = new_dir("answer") / "answer.json"
    path.write_bytes(content.encode("utf-8"))
    return path


def entry(item: dict, keys: tuple) -> dict:
    """The named keys of a report entry (missing ones as None)."""
    return {key: item.get(key) for key in keys}


class BranchRuleCase(unittest.TestCase):
    """Runs branch-rule against saved answers of GitHub."""

    maxDiff = 20000

    @classmethod
    def setUpClass(cls):
        """Uses the shared fake plugin as the engine's plugin root."""
        cls.plugin = shared_plugin()

    def body_path(self, name: str) -> Path:
        """A body file's path in the plugin root the engine was given."""
        return self.plugin / RULESETS_REL / name

    def run_branch_rule(self, rules=None, rulesets=None, *extra,
                        json_report: bool = True) -> Outcome:
        """Runs branch-rule with the answers saved to files (None leaves the option out)."""
        argv = ["branch-rule"]
        if rules is not None:
            argv += ["--rules", write_answer(json.dumps(rules))]
        if rulesets is not None:
            argv += ["--rulesets", write_answer(json.dumps(rulesets))]
        argv += [*extra, *(["--json"] if json_report else [])]
        return run_engine(argv, self.plugin)

    def report(self, rules=None, rulesets=None, *extra, **kwargs) -> dict:
        """Runs branch-rule --json, asserts exit 0 and the report's keys, and returns it."""
        out = self.run_branch_rule(rules, rulesets, *extra, **kwargs)
        self.assertEqual(out.code, 0, out.describe())
        self.assertIsInstance(out.report, dict, out.describe())
        self.assertLessEqual(REPORT_KEYS, set(out.report), out.describe())
        self.assertEqual(out.report["command"], "branch-rule")
        return out.report

    def add_names(self, report: dict) -> list:
        """The names in add, in order."""
        return [item.get("name") for item in report["add"]]

    def held_entries(self, report: dict) -> list:
        """held's entries as name, id, and enforcement, sorted by name."""
        return sorted((entry(item, ("name", "id", "enforcement")) for item in report["held"]),
                      key=lambda item: str(item["name"]))


class BranchRuleAddTest(BranchRuleCase):
    """add, r21, and checks from the rules in force on main."""

    def test_without_rules_adds_r21_first_then_the_check(self):
        """No --rules: nothing is on, so add holds R21's ruleset and then the check's."""
        report = self.report()
        self.assertIs(report["r21"], False)
        self.assertIs(report["checks"], False)
        self.assertEqual(self.add_names(report), [R21_NAME, CHECKS_NAME])
        self.assertEqual(report["held"], [])

    def test_add_names_each_body_by_its_absolute_path_in_the_plugin(self):
        """Each add entry's body is the absolute path of its file in the plugin root."""
        report = self.report()
        expected = {R21_NAME: self.body_path(R21_BODY), CHECKS_NAME: self.body_path(CHECKS_BODY)}
        self.assertEqual(self.add_names(report), list(expected))
        for item in report["add"]:
            with self.subTest(name=item["name"]):
                body = Path(item["body"])
                self.assertTrue(body.is_absolute(), item["body"])
                self.assertEqual(body.resolve(), expected[item["name"]].resolve())
                self.assertTrue(body.is_file(), f"{body} does not exist")

    def test_an_empty_rules_answer_adds_both(self):
        """GitHub's empty list: no rule is on, so both rulesets are added, R21's first."""
        report = self.report(rules=[])
        self.assertEqual((report["r21"], report["checks"]), (False, False))
        self.assertEqual(self.add_names(report), [R21_NAME, CHECKS_NAME])

    def test_r21_rules_from_one_ruleset_keep_r21_out_of_add(self):
        """deletion, non_fast_forward, and pull_request from one ruleset make r21 true."""
        report = self.report(rules=r21_rules(28299856))
        self.assertIs(report["r21"], True)
        self.assertNotIn(R21_NAME, self.add_names(report))

    def test_r21_rules_from_two_rulesets_count_together(self):
        """The three rules spread over two rulesets still make r21 true."""
        rules = [rule("deletion", 1), rule("non_fast_forward", 1), pull_request_rule(2)]
        report = self.report(rules=rules)
        self.assertIs(report["r21"], True)
        self.assertNotIn(R21_NAME, self.add_names(report))

    def test_contract_shape_with_null_parameters_counts(self):
        """Rules whose parameters are null, as in the contract's example, count too."""
        rules = [rule("deletion", 1, None), rule("non_fast_forward", 1, None),
                 pull_request_rule(2)]
        self.assertIs(self.report(rules=rules)["r21"], True)

    def test_any_missing_r21_rule_adds_r21(self):
        """Without any one of the three rules, r21 is false and R21's ruleset is added first."""
        for missing in R21_TYPES:
            with self.subTest(missing=missing):
                report = self.report(rules=r21_rules(7, without=missing))
                self.assertIs(report["r21"], False)
                self.assertEqual(self.add_names(report)[:1], [R21_NAME])

    def test_extra_rule_types_do_not_matter(self):
        """Other rules in force neither make r21 true nor keep it from being true."""
        extras = [rule("creation", 3), rule("required_linear_history", 3),
                  rule("required_signatures", 4)]
        self.assertIs(self.report(rules=r21_rules(5) + extras)["r21"], True)
        report = self.report(rules=extras)
        self.assertIs(report["r21"], False)
        self.assertEqual(self.add_names(report), [R21_NAME, CHECKS_NAME])

    def test_checks_true_when_a_status_check_rule_lists_the_check(self):
        """A required_status_checks rule with the context troy-mode checks makes checks true."""
        report = self.report(rules=[status_rule(9, CHECK_CONTEXT)])
        self.assertIs(report["checks"], True)
        self.assertEqual(self.add_names(report), [R21_NAME])

    def test_checks_true_when_the_check_is_among_other_contexts(self):
        """The context may sit among other required checks."""
        report = self.report(rules=r21_rules(5) + [status_rule(9, "build", CHECK_CONTEXT)])
        self.assertIs(report["checks"], True)
        self.assertEqual(report["add"], [])

    def test_checks_false_for_other_contexts_only(self):
        """A status check rule without the context troy-mode checks leaves checks false."""
        for contexts in (("build",), ("build", "troy-mode check"), ()):
            with self.subTest(contexts=contexts):
                report = self.report(rules=r21_rules(5) + [status_rule(9, *contexts)])
                self.assertIs(report["checks"], False)
                self.assertEqual(self.add_names(report), [CHECKS_NAME])

    def test_checks_false_without_a_status_check_rule(self):
        """R21's rules alone: r21 is true, checks false, and only the check's ruleset is added."""
        report = self.report(rules=r21_rules(5))
        self.assertEqual((report["r21"], report["checks"]), (True, False))
        self.assertEqual(self.add_names(report), [CHECKS_NAME])
        self.assertEqual(Path(report["add"][0]["body"]).resolve(),
                         self.body_path(CHECKS_BODY).resolve())

    def test_both_in_force_adds_nothing(self):
        """R21's rules and the check in force: add and held are empty."""
        report = self.report(rules=r21_rules(5) + [status_rule(6, CHECK_CONTEXT)],
                             rulesets=[ruleset(5, "main", "active"),
                                       ruleset(6, "checks", "active")])
        self.assertEqual((report["r21"], report["checks"]), (True, True))
        self.assertEqual(report["add"], [])
        self.assertEqual(report["held"], [])


class BranchRuleExistingTest(BranchRuleCase):
    """existing and held from the repository's rulesets."""

    def test_existing_lists_every_ruleset_with_id_name_and_enforcement(self):
        """Every ruleset of --rulesets is listed, a disabled one included."""
        rulesets = [ruleset(26676055, "protect", "disabled"),
                    ruleset(28299856, "main only", "active"),
                    ruleset(30000001, "tags", "evaluate")]
        report = self.report(rulesets=rulesets)
        found = sorted((entry(item, ("id", "name", "enforcement")) for item in report["existing"]),
                       key=lambda item: item["id"])
        self.assertEqual(found, [{"id": 26676055, "name": "protect", "enforcement": "disabled"},
                                 {"id": 28299856, "name": "main only", "enforcement": "active"},
                                 {"id": 30000001, "name": "tags", "enforcement": "evaluate"}])

    def test_without_rulesets_existing_is_empty(self):
        """No --rulesets: the repository has none, so existing is empty."""
        report = self.report(rules=r21_rules(5))
        self.assertEqual(report["existing"], [])
        self.assertEqual(report["held"], [])

    def test_an_unrelated_disabled_ruleset_holds_nothing(self):
        """A disabled ruleset of another name is listed and both rulesets are still added."""
        report = self.report(rules=[], rulesets=[ruleset(26676055, "protect", "disabled")])
        self.assertEqual(self.add_names(report), [R21_NAME, CHECKS_NAME])
        self.assertEqual(report["held"], [])

    def test_a_disabled_ruleset_with_r21s_name_holds_r21(self):
        """R21's rules are not on and a disabled ruleset has its name: held, not add."""
        report = self.report(rules=[], rulesets=[ruleset(31, R21_NAME, "disabled")])
        self.assertIs(report["r21"], False)
        self.assertEqual(self.held_entries(report),
                         [{"name": R21_NAME, "id": 31, "enforcement": "disabled"}])
        self.assertEqual(self.add_names(report), [CHECKS_NAME])

    def test_an_active_ruleset_with_r21s_name_but_other_rules_holds_r21(self):
        """A ruleset named like R21's, in force with only deletion, holds R21's ruleset."""
        report = self.report(rules=[rule("deletion", 32), status_rule(33, CHECK_CONTEXT)],
                             rulesets=[ruleset(32, R21_NAME, "active"),
                                       ruleset(33, "checks", "active")])
        self.assertIs(report["r21"], False)
        self.assertEqual(self.held_entries(report),
                         [{"name": R21_NAME, "id": 32, "enforcement": "active"}])
        self.assertEqual(report["add"], [])

    def test_a_ruleset_with_the_checks_name_holds_the_checks_ruleset(self):
        """The check is not on and an evaluate ruleset has its name: held, not add."""
        report = self.report(rules=r21_rules(5),
                             rulesets=[ruleset(5, "main", "active"),
                                       ruleset(34, CHECKS_NAME, "evaluate")])
        self.assertIs(report["checks"], False)
        self.assertEqual(self.held_entries(report),
                         [{"name": CHECKS_NAME, "id": 34, "enforcement": "evaluate"}])
        self.assertEqual(report["add"], [])

    def test_held_works_per_ruleset(self):
        """Only R21's name is taken: R21's ruleset is held and the check's still added."""
        report = self.report(rulesets=[ruleset(35, R21_NAME, "disabled")])
        self.assertEqual([item["name"] for item in report["held"]], [R21_NAME])
        self.assertEqual(self.add_names(report), [CHECKS_NAME])

    def test_both_names_taken_holds_both(self):
        """Both names taken by disabled rulesets: both held with their IDs, nothing added."""
        report = self.report(rules=[], rulesets=[ruleset(36, R21_NAME, "disabled"),
                                                 ruleset(37, CHECKS_NAME, "disabled")])
        self.assertEqual(self.held_entries(report),
                         [{"name": R21_NAME, "id": 36, "enforcement": "disabled"},
                          {"name": CHECKS_NAME, "id": 37, "enforcement": "disabled"}])
        self.assertEqual(report["add"], [])

    def test_a_named_ruleset_is_not_held_when_its_rules_are_in_force(self):
        """r21 and checks true: nothing is held, whatever the rulesets are named."""
        report = self.report(rules=r21_rules(38) + [status_rule(39, CHECK_CONTEXT)],
                             rulesets=[ruleset(38, R21_NAME, "active"),
                                       ruleset(39, CHECKS_NAME, "active"),
                                       ruleset(40, R21_NAME + " (old)", "disabled")])
        self.assertEqual(report["held"], [])
        self.assertEqual(report["add"], [])


class BranchRuleRunTest(BranchRuleCase):
    """Exit codes, the text report, and what branch-rule needs."""

    def assert_runs(self) -> None:
        """branch-rule exits 0 without files, so its exit code 2 below is its own."""
        out = self.run_branch_rule()
        self.assertEqual(out.code, 0, "branch-rule must run before its errors mean anything\n"
                         + out.describe())

    def assert_exit_2(self, option: str, path: Path) -> None:
        """branch-rule with one bad answer file exits 2 and says something."""
        out = run_engine(["branch-rule", option, path, "--json"], self.plugin)
        self.assertEqual(out.code, 2, out.describe())
        self.assertNotEqual((out.stdout + out.stderr).strip(), "")

    def test_a_missing_file_exits_2(self):
        """A file that does not exist, for either option, is exit code 2."""
        self.assert_runs()
        for option in ("--rules", "--rulesets"):
            with self.subTest(option=option):
                self.assert_exit_2(option, new_dir("answer") / "missing.json")

    def test_a_file_that_is_not_json_exits_2(self):
        """A file that is not JSON, empty included, for either option, is exit code 2."""
        self.assert_runs()
        for option in ("--rules", "--rulesets"):
            for content in ("{not json", ""):
                with self.subTest(option=option, content=content):
                    self.assert_exit_2(option, write_answer(content))

    def test_a_json_object_instead_of_a_list_exits_2(self):
        """GitHub's 404 object in place of a list, for either option, is exit code 2."""
        self.assert_runs()
        for option in ("--rules", "--rulesets"):
            with self.subTest(option=option):
                self.assert_exit_2(option, write_answer(json.dumps(NOT_FOUND)))

    def test_text_report_names_r21s_ruleset(self):
        """Without --json, branch-rule exits 0 and its report names R21's ruleset."""
        out = self.run_branch_rule(json_report=False)
        self.assertEqual(out.code, 0, out.describe())
        self.assertIn(R21_NAME, out.stdout)

    def test_runs_outside_a_git_repository(self):
        """--repo naming a folder in no git repository still gives a report."""
        folder = new_dir("plain") / PROJECT
        folder.mkdir()
        with mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(SCRATCH)}):
            report = self.report(None, None, "--repo", folder)
        self.assertEqual(self.add_names(report), [R21_NAME, CHECKS_NAME])
        self.assertEqual(sorted(p.name for p in folder.iterdir()), [])

    def test_calls_no_one(self):
        """branch-rule opens no network connection and runs no gh or curl."""
        commands = []
        real_popen = subprocess.Popen

        def popen(args, *rest, **kwargs):
            commands.append(args)
            return real_popen(args, *rest, **kwargs)

        refused = OSError("branch-rule must not use the network")
        with mock.patch("subprocess.Popen", side_effect=popen), \
                mock.patch.object(socket.socket, "connect", side_effect=refused):
            report = self.report(rules=r21_rules(5), rulesets=[ruleset(5, "main", "active")])
        self.assertEqual(self.add_names(report), [CHECKS_NAME])
        programs = [Path(args.split()[0] if isinstance(args, str) else str(args[0])).stem.lower()
                    for args in commands]
        self.assertFalse({"gh", "curl"} & set(programs), commands)


class BodyCase(unittest.TestCase):
    """Reads one ruleset body file from tstack's plugin folder."""

    name = ""

    @classmethod
    def setUpClass(cls):
        """Loads the body as JSON, or None when it is missing or not JSON."""
        path = PLUGIN_ROOT / RULESETS_REL / cls.name
        try:
            cls.body = json.loads(path.read_bytes().decode("utf-8"))
        except (OSError, ValueError):
            cls.body = None

    def data(self) -> dict:
        """The body, after checking it is a JSON object."""
        self.assertIsInstance(self.body, dict, f"{RULESETS_REL}/{self.name} is not a JSON object")
        return self.body

    def rules_of_type(self, rule_type: str) -> list:
        """The body's rules of one type."""
        return [item for item in self.data().get("rules", []) if item.get("type") == rule_type]

    def assert_ruleset_frame(self, name: str) -> None:
        """Name, target branch, enforcement active, no bypass actor, the default branch."""
        body = self.data()
        self.assertEqual(body.get("name"), name)
        self.assertEqual(body.get("target"), "branch")
        self.assertEqual(body.get("enforcement"), "active")
        self.assertIn("bypass_actors", body)
        self.assertEqual(body["bypass_actors"], [])
        ref_name = body.get("conditions", {}).get("ref_name", {})
        self.assertEqual(ref_name.get("include"), DEFAULT_BRANCH["include"])
        self.assertEqual(ref_name.get("exclude"), DEFAULT_BRANCH["exclude"])


class R21BodyTest(BodyCase):
    """troy-mode/init/rulesets/r21.json, the body of R21's ruleset (design 4.7)."""

    name = R21_BODY

    def test_r21_body_is_a_json_object(self):
        """The body file exists and holds a JSON object."""
        self.data()

    def test_r21_body_names_an_active_branch_ruleset_on_the_default_branch(self):
        """Name, target branch, enforcement active, and the condition ~DEFAULT_BRANCH."""
        self.assert_ruleset_frame(R21_NAME)

    def test_r21_body_has_no_bypass_actor(self):
        """bypass_actors is an empty list, so nobody pushes main, Troy included."""
        self.assertEqual(self.data().get("bypass_actors"), [])

    def test_r21_body_rules_are_exactly_the_three(self):
        """The rules are deletion, non_fast_forward, and pull_request, each once."""
        types = sorted(item.get("type") for item in self.data().get("rules", []))
        self.assertEqual(types, sorted(R21_TYPES))

    def test_r21_body_pull_request_needs_no_approval_or_review_extras(self):
        """0 approvals; no stale dismissal, code owner, last-push, or thread resolution."""
        found = self.rules_of_type("pull_request")
        self.assertEqual(len(found), 1, found)
        parameters = found[0].get("parameters") or {}
        count = parameters.get("required_approving_review_count")
        self.assertIs(type(count), int, parameters)
        self.assertEqual(count, 0)
        for flag in PR_FLAGS:
            with self.subTest(flag=flag):
                self.assertIs(parameters.get(flag), False, parameters)

    def test_r21_body_requires_no_status_check(self):
        """R21's ruleset holds no required_status_checks rule; the check has its own."""
        self.assertEqual(self.rules_of_type("required_status_checks"), [])


class ChecksBodyTest(BodyCase):
    """troy-mode/init/rulesets/checks.json, the body of the check's ruleset."""

    name = CHECKS_BODY

    def status_rule(self) -> dict:
        """The body's one rule, after checking it is the only one and requires checks."""
        rules = self.data().get("rules", [])
        self.assertEqual([item.get("type") for item in rules], ["required_status_checks"])
        return rules[0]

    def test_checks_body_is_a_json_object(self):
        """The body file exists and holds a JSON object."""
        self.data()

    def test_checks_body_names_an_active_branch_ruleset_on_the_default_branch(self):
        """Name, target branch, enforcement active, no bypass actor, ~DEFAULT_BRANCH."""
        self.assert_ruleset_frame(CHECKS_NAME)

    def test_checks_body_has_exactly_one_status_check_rule(self):
        """The only rule is required_status_checks."""
        self.status_rule()

    def test_checks_body_requires_exactly_the_troy_mode_check(self):
        """required_status_checks holds one entry, whose context is troy-mode checks."""
        parameters = self.status_rule().get("parameters") or {}
        checks = parameters.get("required_status_checks")
        self.assertIsInstance(checks, list, parameters)
        self.assertEqual([item.get("context") for item in checks], [CHECK_CONTEXT])

    def test_checks_body_does_not_need_an_up_to_date_branch(self):
        """strict_required_status_checks_policy is false."""
        parameters = self.status_rule().get("parameters") or {}
        self.assertIs(parameters.get("strict_required_status_checks_policy"), False, parameters)

    def test_checks_context_is_the_workflow_job_name(self):
        """The context the ruleset waits for is the name of troy-check's CI job."""
        workflow = (PLUGIN_ROOT / "troy-mode/checks/workflow.yml").read_bytes().decode("utf-8")
        job_names = [line.split("name:", 1)[1].strip() for line in workflow.splitlines()
                     if line.startswith("    name:")]
        parameters = self.status_rule().get("parameters") or {}
        checks = parameters.get("required_status_checks") or [{}]
        self.assertIn(checks[0].get("context"), job_names)


if __name__ == "__main__":
    unittest.main()
