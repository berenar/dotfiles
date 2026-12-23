import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DotfilesTest(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name).resolve()
        self.home = self.root / "home"
        self.bin = self.home / ".local/bin"
        self.bin.mkdir(parents=True)
        self.env = {
            "HOME": str(self.home),
            "PATH": f"{self.bin}:/usr/bin:/bin:/opt/homebrew/bin",
        }
        for name in ("curl", "tmux"):
            (self.bin / name).symlink_to("/usr/bin/false")

    def bootstrap(self):
        scripts = self.root / "scripts"
        scripts.mkdir(exist_ok=True)
        shutil.copy(ROOT / "scripts/bootstrap.sh", scripts)
        for name in ("build-codex-agents-md", "macos-config", "claude-mcp-servers"):
            (scripts / f"{name}.sh").touch()
        for name in ("brew", "claude"):
            if not (self.bin / name).exists():
                (self.bin / name).symlink_to("/usr/bin/true")
        return subprocess.run(
            ["/bin/bash", scripts / "bootstrap.sh"], env=self.env, capture_output=True, text=True
        )

    def test_bootstrap_keeps_runtime_files_outside_checkout_on_rerun(self):
        for name in ("ssh", "claude", "codex"):
            folder = self.root / "dotfiles" / name / f".{name}"
            folder.mkdir(parents=True)
            (folder / "config").touch()
        for _ in range(2):
            result = self.bootstrap()
            self.assertEqual(result.returncode, 0, result.stderr)
            for name in ("ssh", "claude", "codex"):
                folder = self.home / f".{name}"
                self.assertFalse(folder.is_symlink())
                self.assertTrue((folder / "config").is_symlink())
            self.assertEqual((self.home / ".ssh").stat().st_mode & 0o777, 0o700)
            self.assertEqual((self.home / ".ssh/config").stat().st_mode & 0o777, 0o600)

    def test_bootstrap_keeps_t3_runtime_files_outside_checkout(self):
        package = self.root / "dotfiles/t3code/.t3/userdata"
        package.mkdir(parents=True)
        (package / "settings.json").touch()
        result = self.bootstrap()
        self.assertNotIn("stow:", result.stderr)
        userdata = self.home / ".t3/userdata"
        self.assertFalse(userdata.parent.is_symlink())
        self.assertFalse(userdata.is_symlink())
        self.assertTrue((userdata / "settings.json").is_symlink())

    def test_bootstrap_preserves_existing_claude_settings(self):
        ssh = self.root / "dotfiles/ssh/.ssh"
        ssh.mkdir(parents=True)
        (ssh / "config").touch()
        settings = self.home / ".claude-mvst/settings.json"
        settings.parent.mkdir()
        settings.write_text("{}")
        result = self.bootstrap()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Refusing to overwrite", result.stderr)
        self.assertEqual(settings.read_text(), "{}")

    def test_stow_conflict_leaves_other_packages_unlinked(self):
        for name in ("ssh", "codex"):
            folder = self.root / "dotfiles" / name / f".{name}"
            folder.mkdir(parents=True)
            (folder / "config").touch()
        (self.home / ".ssh").mkdir()
        (self.home / ".ssh/config").write_text("existing")
        result = self.bootstrap()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.home / ".codex/config").is_symlink())
        self.assertEqual((self.home / ".ssh/config").read_text(), "existing")

    def test_node_switches_only_when_required(self):
        project = self.home / "project"
        (project / "sub").mkdir(parents=True)
        (project / ".nvmrc").write_text("22")
        nvm = self.home / ".nvm"
        nvm.mkdir()
        (nvm / "nvm.sh").write_text("""
print loaded
nvm_find_nvmrc() { : }
nvm() {
  print "$@"
  [[ ! -f .nvmrc || $(<.nvmrc) != missing ]]
}
""")
        result = subprocess.run(
            ["/bin/zsh", "-dfi", "-c", """
source "$1"
cd project
cd sub
print 24 > ../.nvmrc
cd ..
print missing > .nvmrc
load-nvmrc
cd_up
cd_up 0 && exit 1
[[ $PWD == $HOME ]]
""", "zsh", ROOT / "dotfiles/zshrc/.zshrc"],
            cwd=self.home, env=self.env, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Cannot activate", result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            ["loaded", "use --silent", "use --silent", "use --silent", "use default"],
        )
