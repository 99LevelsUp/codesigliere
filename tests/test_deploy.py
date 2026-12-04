"""Tests of tools/deploy.sh's guards: a clean origin/main checkout, and refusing live copies that changed
since the last deploy (a skill file, the cron script, the park contract module next to it, a hand-written
configuration).

Each test builds its own world in a temporary directory: a bare "origin", a clone holding a copy of
deploy.sh and small stand-ins for the skill, the script, the module and the configuration, and a Hermes home. The
copy runs with HOME and HERMES_HOME inside that directory and a git identity in a clean environment, so
it never sees this repository (in CI a detached merge), its real origin or ~/.hermes.

Standard library only: python3 -m unittest discover -s tests
"""
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEPLOY = os.path.join(ROOT, "tools", "deploy.sh")
SKILL = "skills/roadmap-issue-flow"
LIVE_SKILL = "skills/software-development/roadmap-issue-flow"
STAMP ="data/hermes-flow/deployed-commit"
CLEAN_LINE = "deploy: the checkout must be a clean origin/main"
DRIFT_LINE = "deploy: a live copy changed since"
FILES = {
    f"{SKILL}/SKILL.md": "# skill v1\n",
    f"{SKILL}/references/flow.md": "flow v1\n",
    f"{SKILL}/scripts/issue-triage.py": "print('triage v1')\n",
    f"{SKILL}/scripts/flow_contract.py": "CONTRACT = 1\n",
    "hermes/triage-config.json": '{"projects": []}\n',
}
WITHOUT_CONFIG = {rel: text for rel, text in FILES.items() if rel != "hermes/triage-config.json"}
CONTRACT = f"{SKILL}/scripts/flow_contract.py"
LIVE_CONTRACT = "scripts/flow_contract.py"
# what a deploy before the park contract module installed: everything but the module
WITHOUT_CONTRACT = {rel: text for rel, text in FILES.items() if rel != CONTRACT}


def live_path(rel):
    """Where deploy.sh installs a repository file, relative to the Hermes home."""
    if rel == "hermes/triage-config.json":
        return "data/issue-triage/config.json"
    if rel.endswith("/issue-triage.py"):
        return "scripts/issue-triage.py"
    if rel.endswith("/flow_contract.py"):
        return LIVE_CONTRACT
    return LIVE_SKILL + rel[len(SKILL):]


class DeployTest(unittest.TestCase):
    def setUp(self):
        top = tempfile.mkdtemp(prefix="deploy-test-")
        self.addCleanup(shutil.rmtree, top, True)
        self.origin = os.path.join(top, "origin.git")
        self.repo = os.path.join(top, "repo")
        self.hermes = os.path.join(top, "hermes")
        home = os.path.join(top, "home")
        os.mkdir(home)
        # built from scratch: an inherited GIT_DIR, global configuration or credential helper must not leak in
        self.env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": home, "HERMES_HOME": self.hermes,
            "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0",
            "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
        }
        self.git("init", "-q", "--bare", "-b", "main", self.origin, cwd=top)
        self.git("init", "-q", "-b", "main", self.repo, cwd=top)
        self.git("remote", "add", "origin", self.origin)
        os.makedirs(os.path.join(self.repo, "tools"))
        shutil.copy2(DEPLOY, os.path.join(self.repo, "tools", "deploy.sh"))

    # -- the world --

    def git(self, *args, cwd=None):
        done = subprocess.run(["git", *args], cwd=cwd or self.repo, env=self.env, capture_output=True,
                              text=True, timeout=60)
        self.assertEqual(done.returncode, 0, f"git {' '.join(args)}: {done.stderr}")
        return done.stdout.strip()

    def write(self, base, rel, text):
        path = os.path.join(base, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def read(self, base, rel):
        with open(os.path.join(base, rel)) as f:
            return f.read()

    def commit(self, files, message):
        """Commit the files (path -> text), push to origin's main, return the commit."""
        for rel, text in files.items():
            self.write(self.repo, rel, text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        self.git("push", "-q", "origin", "main")
        return self.git("rev-parse", "HEAD")

    def deploy(self, *args):
        """Run the clone's copy of deploy.sh (never this repository's), return (exit code, stderr)."""
        done = subprocess.run(["bash", os.path.join(self.repo, "tools", "deploy.sh"), *args], cwd=self.repo,
                              env=self.env, capture_output=True, text=True, timeout=120)
        return done.returncode, done.stderr

    def live(self, rel):
        return self.read(self.hermes, rel)

    def stamp(self):
        path = os.path.join(self.hermes, STAMP)
        return self.read(self.hermes, STAMP).strip() if os.path.exists(path) else None

    def assert_refused(self, args, line):
        code, err = self.deploy(*args)
        self.assertEqual(code, 1, err)
        self.assertIn(line, err)

    def assert_deployed(self, args=()):
        code, err = self.deploy(*args)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.stamp(), self.git("rev-parse", "HEAD"))

    def live_skill(self):
        return os.path.join(self.hermes, LIVE_SKILL)

    def assert_installed(self, files):
        """The live copies hold the given repository files (path -> text)."""
        for rel, text in files.items():
            with self.subTest(file=rel):
                self.assertEqual(self.live(live_path(rel)), text)

    def deployed_without_configuration(self):
        """The state an early deploy left: its commit had no configuration and none was installed."""
        old = self.commit(WITHOUT_CONFIG, "v1 without configuration")
        for rel, text in WITHOUT_CONFIG.items():
            self.write(self.hermes, live_path(rel), text)
        self.write(self.hermes, STAMP, old + "\n")
        return old

    def deployed_without_contract(self):
        """The state a deploy before the park contract module left: its commit had no module and none was
        installed."""
        old = self.commit(WITHOUT_CONTRACT, "v1 without the module")
        for rel, text in WITHOUT_CONTRACT.items():
            self.write(self.hermes, live_path(rel), text)
        self.write(self.hermes, STAMP, old + "\n")
        return old

    # -- allowed --

    def test_first_deploy_installs_everything_and_writes_the_stamp(self):
        self.commit(FILES, "v1")
        self.assert_deployed()
        self.assert_installed(FILES)
        # the cron script and the module are installed under scripts/, not inside the live skill
        self.assertFalse(os.path.exists(os.path.join(self.live_skill(), "scripts")))

    def test_module_is_installed_as_a_real_file_next_to_the_script(self):
        self.commit(FILES, "v1")
        self.assert_deployed()
        path = os.path.join(self.hermes, LIVE_CONTRACT)
        self.assertTrue(os.path.isfile(path), "the module is not installed next to the live script")
        self.assertFalse(os.path.islink(path))
        self.assertEqual(self.live(LIVE_CONTRACT), FILES[CONTRACT])
        self.assertFalse(os.path.exists(os.path.join(self.hermes, LIVE_CONTRACT + ".tmp")))

        # a new version of the module reaches the live copy
        self.commit({CONTRACT: "CONTRACT = 2  # longer\n"}, "module v2")
        self.assert_deployed()
        self.assertEqual(self.live(LIVE_CONTRACT), "CONTRACT = 2  # longer\n")

    def test_first_deploy_after_a_commit_without_the_module_is_allowed(self):
        """The PR1 deploy: the last deployed commit has no module and none is live."""
        self.deployed_without_contract()
        self.commit({CONTRACT: FILES[CONTRACT]}, "add the module")

        self.assert_deployed()
        self.assert_installed(FILES)

    def test_the_module_lands_before_the_script(self):
        """A cron run between the two moves must never load a new script without its module: on the first deploy of
        the module (an ImportError in every round until the deploy ends) and on any later one."""
        self.deployed_without_contract()
        self.commit({CONTRACT: FILES[CONTRACT]}, "add the module")
        stubs, log = self.hermes + "-stubs", self.hermes + "-mv.log"
        os.makedirs(stubs)
        mv = shutil.which("mv")
        self.write(stubs, "mv", f'#!/bin/sh\nfor last; do :; done\necho "$last" >>"{log}"\nexec {mv} "$@"\n')
        os.chmod(os.path.join(stubs, "mv"), 0o755)
        self.env["PATH"] = stubs + os.pathsep + self.env["PATH"]
        self.assert_deployed()
        with open(log) as f:
            moved = [os.path.relpath(line.strip(), self.hermes) for line in f]
        self.assertIn(LIVE_CONTRACT, moved)
        self.assertLess(moved.index(LIVE_CONTRACT), moved.index("scripts/issue-triage.py"))

    def test_stamp_without_configuration_and_no_live_configuration_is_allowed(self):
        self.deployed_without_configuration()
        self.commit({"hermes/triage-config.json": FILES["hermes/triage-config.json"]}, "add configuration")

        self.assert_deployed()
        self.assert_installed(FILES)

    # -- refused --

    def test_hand_written_live_configuration_is_refused(self):
        old = self.deployed_without_configuration()
        hand = '{"projects": ["written by hand"]}\n'
        self.write(self.hermes, "data/issue-triage/config.json", hand)
        self.commit({"hermes/triage-config.json": FILES["hermes/triage-config.json"],
                     f"{SKILL}/SKILL.md": "# skill v2\n"}, "add configuration, skill v2")

        self.assert_refused((), DRIFT_LINE)
        self.assertEqual(self.live("data/issue-triage/config.json"), hand)
        self.assertEqual(self.live(LIVE_SKILL + "/SKILL.md"), "# skill v1\n")
        self.assertEqual(self.stamp(), old)

    def test_live_skill_edited_after_a_deploy_is_refused_and_force_installs(self):
        self.commit(FILES, "v1")
        self.assert_deployed()
        old = self.stamp()
        self.write(self.live_skill(), "SKILL.md", "# skill v1, patched live\n")
        # rsync skips a file of the same size and mtime second, and a test writes both copies in one
        # second: a new version must differ in length
        new = {f"{SKILL}/references/flow.md": "flow v2, longer\n"}
        self.commit(new, "flow v2")

        self.assert_refused((), DRIFT_LINE)
        self.assertEqual(self.live(LIVE_SKILL + "/SKILL.md"), "# skill v1, patched live\n")
        self.assertEqual(self.live(LIVE_SKILL + "/references/flow.md"), "flow v1\n")
        self.assertEqual(self.stamp(), old)

        self.assert_deployed(("--force",))
        self.assert_installed({**FILES, **new})

    def test_live_script_edited_after_a_deploy_is_refused(self):
        self.commit(FILES, "v1")
        self.assert_deployed()
        old = self.stamp()
        self.write(self.hermes, "scripts/issue-triage.py", "print('patched live')\n")
        self.commit({f"{SKILL}/SKILL.md": "# skill v2\n"}, "skill v2")

        self.assert_refused((), DRIFT_LINE)
        self.assertEqual(self.live("scripts/issue-triage.py"), "print('patched live')\n")
        self.assertEqual(self.stamp(), old)

    def test_live_module_edited_after_a_deploy_is_refused(self):
        self.commit(FILES, "v1")
        self.assert_deployed()
        old = self.stamp()
        self.write(self.hermes, LIVE_CONTRACT, "CONTRACT = 'patched live'\n")
        self.commit({f"{SKILL}/SKILL.md": "# skill v2\n"}, "skill v2")

        self.assert_refused((), DRIFT_LINE)
        self.assertEqual(self.live(LIVE_CONTRACT), "CONTRACT = 'patched live'\n")
        self.assertEqual(self.live(LIVE_SKILL + "/SKILL.md"), "# skill v1\n")
        self.assertEqual(self.stamp(), old)

    def test_hand_written_live_module_is_refused(self):
        """The last deploy installed no module, so a live one that differs from the repository's was written by
        hand."""
        old = self.deployed_without_contract()
        hand = "CONTRACT = 'written by hand'\n"
        self.write(self.hermes, LIVE_CONTRACT, hand)
        self.commit({CONTRACT: FILES[CONTRACT]}, "add the module")

        self.assert_refused((), DRIFT_LINE)
        self.assertEqual(self.live(LIVE_CONTRACT), hand)
        self.assertEqual(self.stamp(), old)

    def test_dirty_checkout_is_refused(self):
        self.commit(FILES, "v1")
        self.write(self.repo, f"{SKILL}/SKILL.md", "# skill, not committed\n")

        self.assert_refused((), CLEAN_LINE)
        self.assertIsNone(self.stamp())
        self.assertFalse(os.path.exists(self.live_skill()))

    def test_head_not_origin_main_is_refused(self):
        self.commit(FILES, "v1")
        self.write(self.repo, f"{SKILL}/SKILL.md", "# skill, not pushed\n")
        self.git("commit", "-q", "-am", "not pushed")

        self.assert_refused((), CLEAN_LINE)
        self.assertIsNone(self.stamp())
        self.assertFalse(os.path.exists(self.live_skill()))

    # -- known bugs --

    @unittest.expectedFailure
    def test_bug_45_live_copy_already_carried_into_the_repo_is_allowed(self):
        """#45: a live patch carried into the repository verbatim is not drift any more, but the deploy
        compares the live copy only with the last deployed commit and refuses it."""
        self.commit(FILES, "v1")
        self.assert_deployed()
        carried = "# skill v1, patched live and carried into the repo\n"
        self.write(self.live_skill(), "SKILL.md", carried)
        self.commit({f"{SKILL}/SKILL.md": carried}, "carry the live patch")

        code, err = self.deploy()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.stamp(), self.git("rev-parse", "HEAD"))
        self.assert_installed({**FILES, f"{SKILL}/SKILL.md": carried})


if __name__ == "__main__":
    unittest.main()
