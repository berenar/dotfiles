import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class AgentConfigSyncTest(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name).resolve()
        self.home = self.root / "home"
        self.bin = self.root / "bin"
        self.home.mkdir()
        self.bin.mkdir()
        self.launchctl_log = self.root / "launchctl.log"
        self.stub_launchctl("exit 0")
        self.env = {
            "HOME": str(self.home),
            "PATH": f"{self.bin}:/usr/bin:/bin",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
        }
        self.origin = self.root / "origin"
        (self.origin / "scripts").mkdir(parents=True)
        shutil.copy(ROOT / "scripts/agent-config-sync.sh", self.origin / "scripts")
        claude = self.origin / "dotfiles/claude/.claude"
        (claude / "agents").mkdir(parents=True)
        (claude / "hooks").mkdir()
        (claude / "agents/worker.md").touch()
        (claude / "hooks/hook.sh").touch()
        (claude / "keybindings.json").write_text("{}")
        (claude / "CLAUDE.md").write_text("@~/.agents/instructions/rules.md\n")
        (claude / "commands").symlink_to("../../agents/.agents/commands")
        self.settings = claude / "settings.json"
        self.settings.write_text(
            json.dumps({"attribution": {"pr": ""}, "env": {"FILE": "/Users/berenar/.agents/env.sh"}})
        )
        agents = self.origin / "dotfiles/agents/.agents"
        for path in ("commands/.gitkeep", "instructions/rules.md", "skills/commit/SKILL.md", "skills/old/SKILL.md"):
            (agents / path).parent.mkdir(parents=True, exist_ok=True)
            (agents / path).write_text("one")
        codex = self.origin / "dotfiles/codex/.codex"
        codex.mkdir(parents=True)
        (codex / "AGENTS.md").touch()
        self.git(self.origin, "init", "-q", "-b", "main")
        self.commit(self.origin)
        self.clone = self.home / "dotfiles"
        self.git(self.root, "clone", "-q", str(self.origin), str(self.clone))
        self.claude = self.home / ".claude"

    def stub_launchctl(self, body):
        stub = self.bin / "launchctl"
        stub.write_text(f'#!/bin/bash\necho "$*" >>"{self.launchctl_log}"\n{body}\n')
        stub.chmod(0o755)

    def git(self, folder, *arguments):
        subprocess.run(["git", "-C", folder, *arguments], env=self.env, check=True, capture_output=True)

    def commit(self, folder):
        self.git(folder, "add", "-A")
        self.git(folder, "commit", "-q", "-m", "change")

    def sync(self, *arguments):
        return subprocess.run(
            ["/bin/bash", self.clone / "scripts/agent-config-sync.sh", *arguments],
            env=self.env, capture_output=True, text=True,
        )

    def assert_synced(self, *arguments):
        result = self.sync(*arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def test_links_config_and_uses_this_home_in_settings(self):
        self.assert_synced()
        self.assertTrue((self.home / ".agents/instructions/rules.md").is_file())
        for path in ("CLAUDE.md", "agents/worker.md", "hooks/hook.sh", "commands/.gitkeep", "skills/commit/SKILL.md"):
            self.assertTrue((self.claude / path).is_file(), path)
        settings = json.loads((self.claude / "settings.json").read_text())
        self.assertEqual(settings["env"]["FILE"], f"{self.home}/.agents/env.sh")
        self.assertEqual(settings["attribution"], {"pr": ""})
        self.assertFalse((self.home / ".codex").exists())

    def test_second_run_changes_nothing(self):
        self.assert_synced()
        self.assertEqual(self.assert_synced().stdout, "")

    def test_next_run_brings_new_skills_and_settings_and_removes_old_ones(self):
        self.assert_synced()
        skills = self.origin / "dotfiles/agents/.agents/skills"
        (skills / "new").mkdir()
        (skills / "new/SKILL.md").touch()
        shutil.rmtree(skills / "old")
        self.settings.write_text('{"model": "opus"}')
        self.commit(self.origin)
        self.assert_synced()
        self.assertTrue((self.claude / "skills/new/SKILL.md").exists())
        self.assertFalse((self.claude / "skills/old").is_symlink())
        self.assertEqual(json.loads((self.claude / "settings.json").read_text()), {"model": "opus"})

    def test_keeps_files_that_were_there_before(self):
        synced = self.claude / "skills/synced/docs/SKILL.md"
        synced.parent.mkdir(parents=True)
        synced.touch()
        foreign = self.claude / "skills/foreign"
        foreign.symlink_to("/nonexistent")
        (self.claude / "settings.json").write_text('{"theme": "auto"}')
        (self.claude / "CLAUDE.md").write_text("mine")
        self.assert_synced()
        self.assertTrue(synced.exists())
        self.assertTrue(foreign.is_symlink())
        self.assertEqual((self.claude / "settings.json.before-sync").read_text(), '{"theme": "auto"}')
        self.assertEqual((self.claude / "CLAUDE.md.before-sync").read_text(), "mine")

    def test_restores_settings_that_changed_on_this_machine(self):
        self.assert_synced()
        expected = (self.claude / "settings.json").read_text()
        for _ in range(2):
            (self.claude / "settings.json").write_text("{}")
            self.assert_synced()
            self.assertEqual((self.claude / "settings.json").read_text(), expected)

    def test_links_codex_instructions_when_codex_is_used(self):
        (self.home / ".codex").mkdir()
        self.assert_synced()
        self.assertTrue((self.home / ".codex/AGENTS.md").is_symlink())

    def test_failed_pull_still_links_and_reports_the_error(self):
        shutil.move(self.origin, self.root / "moved")
        result = self.sync()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Pull failed", result.stderr)
        self.assertTrue((self.claude / "CLAUDE.md").exists())

    def test_local_commit_is_not_overwritten(self):
        (self.clone / "local").touch()
        self.commit(self.clone)
        (self.origin / "remote").touch()
        self.commit(self.origin)
        self.assertEqual(self.sync().returncode, 1)
        self.assertTrue((self.clone / "local").exists())

    def test_refuses_a_machine_that_uses_stow(self):
        self.claude.symlink_to(self.clone / "dotfiles/claude/.claude")
        self.assertEqual(self.sync().returncode, 1)
        self.assertFalse((self.home / ".agents").exists())

    def test_install_writes_a_valid_job(self):
        self.assert_synced("install")
        plist = self.home / "Library/LaunchAgents/com.berenar.agent-config-sync.plist"
        subprocess.run(["plutil", "-lint", plist], check=True, capture_output=True)
        self.assertIn(f"bootstrap gui/{os.getuid()} {plist}", self.launchctl_log.read_text())

    def test_install_falls_back_to_the_user_domain(self):
        self.stub_launchctl('[[ "$2" != gui/* ]]')
        self.assert_synced("install")
        self.assertIn(f"bootstrap user/{os.getuid()}", self.launchctl_log.read_text())


if __name__ == "__main__":
    unittest.main()
