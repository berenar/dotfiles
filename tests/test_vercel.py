import json
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WRAPPER_DIR = ROOT / "dotfiles/vercel/.local/libexec/vercel-accounts"
PERSONAL_TEAM = "team_GwC6QsoTWHZiOdd9ipnL05Ui"
WORK_TEAM = "team_other"


class VercelWrapperTest(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name).resolve()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        for name in ("vercel", "vc"):
            cli = self.bin / name
            cli.write_text('#!/bin/bash\nprintf "%s\\n" "${0##*/}" "$@"\nexit 7\n')
            cli.chmod(0o755)
        self.personal_flags = ["--global-config", f"{self.root}/.config/vercel-berenar"]

    def link(self, name, team, indent=None, file="project.json"):
        project = self.root / name
        (project / ".vercel").mkdir(parents=True)
        content = {"orgId": team} if file == "project.json" else {"projects": [{"orgId": team}]}
        (project / ".vercel" / file).write_text(json.dumps(content, indent=indent))
        return project

    def run_cli(self, cwd, *args, command="vercel", path=None, **env):
        return subprocess.run(
            [WRAPPER_DIR / command, *args],
            cwd=cwd,
            env={"HOME": str(self.root), "PATH": path or f"{WRAPPER_DIR}:{self.bin}:/usr/bin:/bin", **env},
            capture_output=True, text=True, timeout=10,
        )

    def assert_args(self, result, *expected, command="vercel"):
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [command, *expected])

    def test_personal_project_uses_the_personal_login(self):
        for name, indent, file in (("a", None, "project.json"), ("b", 2, "project.json"), ("c", 2, "repo.json")):
            with self.subTest(name):
                project = self.link(name, PERSONAL_TEAM, indent, file)
                self.assert_args(self.run_cli(project, "deploy", "--prod"), *self.personal_flags, "deploy", "--prod")

    def test_subfolder_uses_the_login_of_its_project(self):
        folder = self.link("a", PERSONAL_TEAM) / "src/deep"
        folder.mkdir(parents=True)
        self.assert_args(self.run_cli(folder, "ls"), *self.personal_flags, "ls")

    def test_nearest_project_wins(self):
        self.link("a", PERSONAL_TEAM)
        self.assert_args(self.run_cli(self.link("a/b", WORK_TEAM), "ls"), "ls")

    def test_other_and_unlinked_projects_use_the_default_login(self):
        self.assert_args(self.run_cli(self.link("a", WORK_TEAM), "ls"), "ls")
        self.assert_args(self.run_cli(self.root), )

    def test_cwd_flag_picks_the_project(self):
        project = str(self.link("my project", PERSONAL_TEAM))
        self.assert_args(self.run_cli(self.root, "ls", "--cwd", project), *self.personal_flags, "ls", "--cwd", project)
        self.assert_args(self.run_cli(self.root, f"--cwd={project}"), *self.personal_flags, f"--cwd={project}")

    def test_explicit_account_is_kept(self):
        project = self.link("a", PERSONAL_TEAM)
        for args in (["-Q", "x"], ["--global-config=x"], ["--token", "x"], ["-t", "x"]):
            with self.subTest(args):
                self.assert_args(self.run_cli(project, "ls", *args), "ls", *args)
        self.assert_args(self.run_cli(project, "ls", VERCEL_TOKEN="x"), "ls")

    def test_vc_alias_works(self):
        project = self.link("a", PERSONAL_TEAM)
        self.assert_args(self.run_cli(project, "ls", command="vc"), *self.personal_flags, "ls", command="vc")

    def test_stowed_wrapper_does_not_call_itself(self):
        stowed = self.root / "stowed"
        stowed.symlink_to(WRAPPER_DIR)
        path = f"{stowed}:{WRAPPER_DIR}:{self.bin}:/usr/bin:/bin"
        self.assert_args(self.run_cli(self.root, "ls", path=path), "ls")

    def test_missing_cli_fails_with_a_message(self):
        result = self.run_cli(self.root, "ls", path=f"{WRAPPER_DIR}:/usr/bin:/bin")
        self.assertEqual(result.returncode, 127)
        self.assertIn("no vercel CLI found", result.stderr)
