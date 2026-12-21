import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLAUDE = ROOT / "dotfiles/claude/.claude"
INSTRUCTIONS = ROOT / "dotfiles/agents/.agents/instructions"
OUTPUT = Path("dotfiles/codex/.codex/AGENTS.md")
BUILD = Path("scripts/build-codex-agents-md.sh")


class InstructionsTest(unittest.TestCase):
    def test_imports_cover_every_instruction_once(self):
        imports = (CLAUDE / "CLAUDE.md").read_text().splitlines()
        expected = [f"@~/.agents/instructions/{file.name}" for file in INSTRUCTIONS.glob("*.md")]
        self.assertCountEqual(imports, expected)

    def test_generation_is_current_atomic_and_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in (BUILD, (CLAUDE / "CLAUDE.md").relative_to(ROOT)):
                (root / path).parent.mkdir(parents=True)
                shutil.copy(ROOT / path, root / path)
            shutil.copytree(INSTRUCTIONS, root / INSTRUCTIONS.relative_to(ROOT))
            command = ["/bin/bash", root / BUILD]
            subprocess.run(command, check=True, capture_output=True)
            generated = root / OUTPUT
            expected = (ROOT / OUTPUT).read_bytes()
            self.assertEqual(generated.read_bytes(), expected)
            inode = generated.stat().st_ino
            subprocess.run(command, check=True, capture_output=True)
            self.assertEqual(generated.stat().st_ino, inode)
            (root / INSTRUCTIONS.relative_to(ROOT) / "responding.md").unlink()
            result = subprocess.run(command, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(generated.read_bytes(), expected)


class ClaudeHooksTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.transcript = self.home / "sample session.jsonl"
        self.calls = self.home / "calls"
        self.calls.touch()
        tmux = self.home / "tmux"
        tmux.write_text('#!/bin/bash\necho "$@" >> "$HOME/calls"\n')
        tmux.chmod(0o700)

    def run_stop(self, payload):
        subprocess.run(
            ["/bin/bash", CLAUDE / "hooks/flag-tmux-window.sh"],
            input=json.dumps(payload),
            text=True,
            env={
                "PATH": f"{self.home}:{os.environ['PATH']}",
                "HOME": str(self.home),
                "TMUX": "test",
                "TMUX_PANE": "%1",
            },
            check=True,
        )
        return self.calls.read_text()

    def test_subagents_leave_window_state_alone(self):
        self.assertEqual(self.run_stop({"agent_id": "child"}), "")
        self.assertEqual(self.run_stop({"transcript_path": "/subagents/child.jsonl"}), "")

    def test_only_latest_turn_controls_alerts(self):
        pending = '{"subtype": "turn_duration", "pendingBackgroundAgentCount": 2}'
        done = '{"subtype":"turn_duration"}'
        self.transcript.write_text(f"{done}\n{pending}\n" + "{}\n" * 10000)
        payload = {"transcript_path": str(self.transcript)}
        self.assertEqual(self.run_stop(payload), "set-option -uw -t %1 @claude_running\n")
        with self.transcript.open("a") as transcript:
            transcript.write(done + "\n")
        self.assertIn("display-message", self.run_stop(payload))

    def test_stop_and_notification_have_one_handler_each(self):
        hooks = json.loads((CLAUDE / "settings.json").read_text())["hooks"]
        for event in ("Stop", "Notification"):
            commands = [hook["command"] for group in hooks[event] for hook in group["hooks"]]
            self.assertEqual(commands, ["$HOME/.claude/hooks/flag-tmux-window.sh"])
