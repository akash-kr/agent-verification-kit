"""The setup's own check: agent-check must refuse each bad push or commit and allow its good twin.

Run: python3 tests/test_agent_check.py   (no network, no dependencies; builds throwaway repos)
"""
import hashlib
import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "scripts" / "agent-check"
RUNNER = """\
import glob, importlib.util
for file in glob.glob("tests/test_*.py"):
    spec = importlib.util.spec_from_file_location("t", file); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for n in [n for n in dir(m) if n.startswith("test_")]:
        getattr(m, n)()
"""
CONFIG = 'test = "python3 run.py"\ntests = "tests/"\n'


def sh(cwd, *cmd, ok=True):
    run = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if ok and run.returncode != 0:
        raise AssertionError(f"{cmd} failed: {run.stdout}{run.stderr}")
    return run


class Practice(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        origin, self.repo = self.tmp / "origin.git", self.tmp / "work"
        sh(self.tmp, "git", "init", "-q", "--bare", "-b", "main", str(origin))
        sh(self.tmp, "git", "clone", "-q", str(origin), str(self.repo))
        self.write("run.py", RUNNER)
        self.write(".gitignore", "__pycache__/\n.test-tmp/\n")
        self.write("agent-check.toml", CONFIG)
        self.write("app.py", "def total(xs):\n    return sum(xs)\n")
        self.write("tests/test_app.py", "from app import total\n\ndef test_total():\n    assert total([1, 2]) == 3\n")
        self.commit("start")
        sh(self.repo, "git", "push", "-q", "-u", "origin", "main")

    def write(self, path, text):
        (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / path).write_text(text)

    def commit(self, msg):
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", msg)

    def check(self, *args, stdin=""):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        return subprocess.run(["python3", str(TOOL), *args], cwd=self.repo, capture_output=True, text=True, env=env, input=stdin)

    def add_test(self, body):
        self.write("tests/test_app.py", (self.repo / "tests/test_app.py").read_text() + textwrap.dedent(body))
        self.commit("change")

    def weaken(self):
        """A push whose diff the checks must read: it rewrites an assertion, which every push with a base lists."""
        self.write("tests/test_app.py", (self.repo / "tests/test_app.py").read_text().replace("== 3", "> 0"))
        self.commit("weaken")

    # --- push ---
    def test_a_push_with_uncommitted_changes_is_refused_as_the_suite_would_not_run_the_commit(self):
        self.write("app.py", "def total(xs):\n    return 0\n")
        self.commit("break")
        self.write("app.py", "def total(xs):\n    return sum(xs)\n")  # the fix, left uncommitted
        run = self.check("push")
        self.assertEqual(run.returncode, 1)
        self.assertIn("uncommitted", run.stderr)
        sh(self.repo, "git", "reset", "-q", "--hard", "origin/main")
        self.write("helper.py", "X = 1\n")  # an untracked file the suite could import
        run = self.check("push")
        self.assertEqual(run.returncode, 1)
        self.assertIn("helper.py", run.stderr)

    def test_ci_checks_the_commits_after_a_given_base_without_fetching_or_rerunning_the_suite(self):
        start = sh(self.repo, "git", "rev-parse", "HEAD").stdout.strip()
        self.write("app.py", "def total(xs):\n    return 0\n")  # the suite would fail, and --no-suite skips it
        self.add_test('\ndef test_two():\n    assert total([2, 2]) == 0\n')
        sh(self.repo, "git", "remote", "remove", "origin")  # CI never fetches
        run = self.check("push", "--base", start, "--no-suite")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.write("agent-check.toml", CONFIG + '[gates]\nguard = "enforce"\n')
        self.add_test("\ndef test_two():\n    assert True\n")  # the checks still read the commits after the base
        run = self.check("push", "--base", start, "--no-suite")
        self.assertEqual(run.returncode, 1)
        self.assertIn("test_two is defined more than once", run.stderr)

    def test_a_test_defined_twice_is_refused_and_a_helper_class_is_not_a_test(self):
        self.write("agent-check.toml", CONFIG + '[gates]\nguard = "enforce"\n')
        self.commit("enforce the guard")
        sh(self.repo, "git", "push", "-q")
        self.add_test('\nif True:\n    def test_branch():\n        assert True\nelse:\n    def test_branch():\n        assert True\n')
        run = self.check("push")
        self.assertEqual(run.returncode, 1)
        self.assertIn("test_branch is defined more than once", run.stderr)
        sh(self.repo, "git", "reset", "-q", "--hard", "origin/main")
        self.add_test("\nclass Helper:\n    def test_connection(self):\n        return True\n")
        run = self.check("push")
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_a_push_needs_real_app_proof_newer_than_the_last_commit_but_ci_does_not(self):
        self.write("agent-check.toml", CONFIG + 'fresh = [".test-tmp/check-*/passed"]\n')
        self.commit("ask for proof")
        start = sh(self.repo, "git", "rev-parse", "HEAD~1").stdout.strip()
        run = self.check("push")
        self.assertEqual(run.returncode, 1)
        self.assertIn("no .test-tmp/check-*/passed from a passing run on this commit", run.stderr)
        head = sh(self.repo, "git", "rev-parse", "HEAD").stdout.strip()
        proof = self.repo / ".test-tmp/check-8798/passed"
        proof.parent.mkdir(parents=True)
        proof.write_text(f"{start}\nclean\n")  # a run on an earlier commit does not count, however new the file
        self.assertEqual(self.check("push").returncode, 1)
        proof.write_text(f"{head}\ndirty\n")  # nor a run with uncommitted changes
        self.assertEqual(self.check("push").returncode, 1)
        proof.write_text(f"{head}\nclean\n")  # nor a proof with no screenshot hashes
        self.assertEqual(self.check("push").returncode, 1)
        shot = proof.parent / "feed.png"
        shot.write_bytes(b"real screenshot")
        digest = hashlib.sha256(b"real screenshot").hexdigest()
        proof.write_text(f"{head}\nclean\n{digest}  {shot}\n")
        self.assertEqual(self.check("push").returncode, 0, self.check("push").stderr)
        shot.write_bytes(b"swapped later")  # a screenshot changed after the run does not count
        self.assertEqual(self.check("push").returncode, 1)
        proof.unlink()
        self.assertEqual(self.check("push", "--base", start, "--no-suite").returncode, 0)
        self.assertEqual(self.check("push", "--base", start).returncode, 0)  # CI running the suite still has no proof to show

    def test_docs_only_pushes_and_branch_deletes_need_no_proof_and_another_commit_is_refused(self):
        self.write("agent-check.toml", CONFIG + 'fresh = [".test-tmp/check-*/passed"]\n')
        self.commit("ask for proof")
        sh(self.repo, "git", "push", "-q")
        self.write("README.md", "notes\n")
        self.commit("docs only")
        self.assertEqual(self.check("push").returncode, 0, self.check("push").stderr)
        zero = "0" * 40
        self.assertEqual(self.check("push", "--hook", stdin=f"(delete) {zero} refs/heads/old {'a' * 40}\n").returncode, 0)
        other = f"refs/heads/x {'b' * 40} refs/heads/main {zero}\n"
        run = self.check("push", "--hook", stdin=other)
        tag = f"refs/tags/v1 {'c' * 40} refs/tags/v1 {zero}\n"
        self.assertEqual(self.check("push", "--hook", stdin=tag).returncode, 0)
        self.assertEqual(run.returncode, 1)
        self.assertIn("only on the checked-out commit", run.stderr)

    def test_a_commit_staging_a_high_stakes_path_suggests_a_review_before_the_push(self):
        self.write("agent-check.toml", CONFIG + 'review = ["app.py"]\n')
        self.commit("watch app.py")
        self.write("app.py", "def total(xs):\n    return sum(xs)  # touched\n")
        sh(self.repo, "git", "add", "app.py")
        run = self.check("commit")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("fresh review suggested before you push", run.stderr)
        self.assertIn("app.py", run.stderr)

    def test_a_failing_suite_is_refused(self):
        self.write("app.py", "def total(xs):\n    return 0\n")
        self.commit("break")
        run = self.check("push")
        self.assertEqual(run.returncode, 1)
        self.assertIn("full suite failed", run.stderr)

    def test_a_push_behind_upstream_is_refused(self):
        other = self.tmp / "other"
        sh(self.tmp, "git", "clone", "-q", str(self.tmp / "origin.git"), str(other))
        (other / "x.txt").write_text("x")
        sh(other, "git", "add", "x.txt")
        sh(other, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "other")
        sh(other, "git", "push", "-q")
        run = self.check("push")
        self.assertEqual(run.returncode, 1)
        self.assertIn("behind", run.stderr)

    def test_a_rewritten_assertion_is_listed(self):
        self.write("tests/test_app.py", (self.repo / "tests/test_app.py").read_text().replace("== 3", "> 0"))
        self.commit("weaken")
        run = self.check("push")
        self.assertIn("assertions removed or rewritten", run.stderr)
        self.assertIn("== 3", run.stderr)

    # --- commit ---
    def test_a_staged_credential_is_refused(self):
        self.write("config.py", 'API_KEY = "sk-' + "a" * 32 + '"\n')
        sh(self.repo, "git", "add", "config.py")
        run = self.check("commit")
        self.assertEqual(run.returncode, 1)
        self.assertIn("credential", run.stderr)

    def test_an_untracked_file_beside_a_staged_one_is_refused_and_allowed_once_added(self):
        self.write("app.py", "def total(xs):\n    return sum(xs)  # same\n")
        self.write("helper.py", "X = 1\n")
        sh(self.repo, "git", "add", "app.py")
        self.assertIn("helper.py: untracked", self.check("commit").stderr)
        sh(self.repo, "git", "add", "helper.py")
        self.assertEqual(self.check("commit").returncode, 0)

    # --- questions, gate modes, CI config from base, audit ---
    def test_a_commit_prints_only_the_questions_its_paths_trigger(self):
        self.write("agent-check.toml", CONFIG + '[[question]]\npaths = ["app.py"]\nask = "Does total still add every item?"\n'
                   '[[question]]\npaths = ["billing/"]\nask = "Can this charge twice?"\n')
        self.commit("questions")
        self.write("app.py", "def total(xs):\n    return sum(xs)  # touched\n")
        sh(self.repo, "git", "add", "app.py")
        run = self.check("commit")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("Does total still add every item?", run.stderr)
        self.assertNotIn("Can this charge twice?", run.stderr)

    def test_a_gate_in_observe_mode_reports_and_logs_without_blocking_and_off_is_silent(self):
        proof = 'fresh = [".test-tmp/check-*/passed"]\n'
        self.write("agent-check.toml", CONFIG + proof + '[gates]\nfresh = "observe"\n')
        self.commit("observe fresh")
        run = self.check("push")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("would refuse", run.stderr)
        self.assertIn("no .test-tmp/check-*/passed", (self.repo / ".git/agent-check-observe.log").read_text())
        self.write("agent-check.toml", CONFIG + proof + '[gates]\nfresh = "off"\n')
        self.commit("fresh off")
        run = self.check("push")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotIn(".test-tmp", run.stderr)

    def test_an_unknown_gate_or_mode_is_refused(self):
        self.write("agent-check.toml", CONFIG + '[gates]\nguard = "warn"\n')
        self.commit("bad mode")
        run = self.check("push")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("modes are off, observe, enforce", run.stderr)

    def test_ci_reads_the_gates_from_the_base_so_a_change_cannot_loosen_its_own(self):
        self.write("agent-check.toml", CONFIG + '[gates]\nguard = "enforce"\n')
        self.commit("enforce the guard")
        start = sh(self.repo, "git", "rev-parse", "HEAD").stdout.strip()
        self.write("agent-check.toml", CONFIG + '[gates]\nguard = "off"\n')
        sh(self.repo, "git", "rm", "-q", "tests/test_app.py")
        self.commit("turn the guard off and delete a test")
        self.assertEqual(self.check("push", "--base", start, "--no-suite").returncode, 0)
        run = self.check("push", "--base", start, "--no-suite", "--config-from", start)
        self.assertEqual(run.returncode, 1)
        self.assertIn("[test-deleted] tests/test_app.py", run.stderr)
        self.assertEqual(self.check("push", "--base", start, "--config-from").returncode, 2)

    # --- found in review ---
    def test_a_new_branch_with_no_upstream_or_origin_head_still_gets_every_check(self):
        sh(self.repo, "git", "config", "remote.origin.followRemoteHEAD", "never")
        sh(self.repo, "git", "remote", "set-head", "origin", "-d", ok=False)
        sh(self.repo, "git", "checkout", "-q", "-b", "feature")
        self.weaken()
        run = self.check("push")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("assertions removed or rewritten", run.stderr)

    def test_a_first_push_to_an_empty_remote_runs_only_the_suite(self):
        empty = self.tmp / "empty.git"
        sh(self.tmp, "git", "init", "-q", "--bare", "-b", "main", str(empty))
        sh(self.repo, "git", "remote", "set-url", "origin", str(empty))
        sh(self.repo, "git", "branch", "--unset-upstream")
        sh(self.repo, "git", "update-ref", "-d", "refs/remotes/origin/main")
        sh(self.repo, "git", "remote", "set-head", "origin", "-d", ok=False)
        run = self.check("push")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("first push", run.stderr)

    def test_config_from_a_commit_that_does_not_exist_is_refused(self):
        start = sh(self.repo, "git", "rev-parse", "HEAD").stdout.strip()
        run = self.check("push", "--base", start, "--no-suite", "--config-from", "0" * 40)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("cannot read agent-check.toml", run.stderr)

    def test_a_question_without_an_ask_is_refused_by_name(self):
        self.write("agent-check.toml", CONFIG + '[[question]]\npaths = ["app.py"]\n')
        sh(self.repo, "git", "add", "agent-check.toml")
        run = self.check("commit")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("[[question]]", run.stderr)

    def test_an_untracked_file_beside_a_staged_one_is_found_in_a_folder_with_a_space(self):
        self.write("my dir/app.py", "X = 1\n")
        self.write("my dir/helper.py", "Y = 1\n")
        sh(self.repo, "git", "add", "my dir/app.py")
        self.assertIn("my dir/helper.py: untracked", self.check("commit").stderr)

    def test_audit_names_questions_that_match_no_file(self):
        self.write("agent-check.toml", CONFIG + '[[question]]\npaths = ["billing/"]\nask = "Twice?"\n')
        self.commit("a question")
        run = self.check("audit")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('question "Twice?" matches no tracked file', run.stdout)

    def test_git_settings_that_change_diff_output_do_not_hide_a_credential_or_a_rewritten_assertion(self):
        for setting in ("color.ui=always", "diff.noprefix=true", "diff.mnemonicPrefix=true"):
            k, v = setting.split("=")
            sh(self.repo, "git", "config", k, v)
        self.write("conf.py", 'api_key = "abcdefghijklmnop1234567890"\n')
        sh(self.repo, "git", "add", "conf.py")
        self.assertEqual(self.check("commit").returncode, 1)
        sh(self.repo, "git", "rm", "-q", "--cached", "conf.py")
        (self.repo / "conf.py").unlink()
        self.weaken()
        self.assertIn("tests/test_app.py: assert total([1, 2]) == 3", self.check("push").stderr)

    def test_a_push_from_a_subfolder_gets_every_check(self):
        self.weaken()
        (self.repo / "sub").mkdir()
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        run = subprocess.run(["python3", str(TOOL), "push"], cwd=self.repo / "sub", capture_output=True, text=True, env=env)
        self.assertIn("assertions removed or rewritten", run.stderr)

    def test_a_new_branch_with_a_remote_not_named_origin_still_gets_every_check(self):
        sh(self.repo, "git", "remote", "rename", "origin", "up")
        sh(self.repo, "git", "checkout", "-q", "-b", "feature")
        self.weaken()
        run = self.check("push")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("assertions removed or rewritten", run.stderr)

    def test_a_new_branch_cut_before_main_moved_is_not_called_behind(self):
        sh(self.repo, "git", "config", "remote.origin.followRemoteHEAD", "never")
        sh(self.repo, "git", "remote", "set-head", "origin", "-d", ok=False)
        sh(self.repo, "git", "checkout", "-q", "-b", "feature")
        sh(self.repo, "git", "checkout", "-q", "main")
        self.write("app.py", "def total(xs):\n    return sum(xs)  # main moved\n")
        self.commit("main moves")
        sh(self.repo, "git", "push", "-q", "--no-verify", "origin", "main")
        sh(self.repo, "git", "checkout", "-q", "feature")
        self.write("notes.md", "x\n")
        self.commit("feature work")
        run = self.check("push")
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_a_single_question_table_is_refused_by_name(self):
        for text in ('[question]\npaths = ["app.py"]\nask = "x?"\n', '[[question]]\npaths = [1]\nask = "x?"\n'):
            self.write("agent-check.toml", CONFIG + text)
            sh(self.repo, "git", "add", "agent-check.toml")
            run = self.check("commit")
            self.assertIn("[[question]]", run.stderr, text)
            self.assertNotIn("Traceback", run.stderr, text)


if __name__ == "__main__":
    unittest.main()
