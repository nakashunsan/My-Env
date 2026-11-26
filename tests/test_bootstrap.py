"""Verify bootstrap orchestration without installing packages or modifying this Mac."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BootstrapTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.bin = self.home / 'bin'
        self.bin.mkdir()
        self.log = self.home / 'commands.log'
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(('MISE_', 'PYENV_', 'NODENV_', 'XDG_', 'ZDOTDIR'))}
        self.env.update(HOME=str(self.home), PATH=f'{self.bin}:/usr/bin:/bin:/usr/sbin:/sbin',
                        XDG_CONFIG_HOME=str(self.home / '.config'), LOG=str(self.log))
        for name in ('brew', 'mise', 'xcode-select', 'code', 'cursor', 'windsurf'):
            p = self.bin / name
            p.write_text('#!/bin/sh\nprintf "%s\\n" "' + name + ' $*" >> "$LOG"\n')
            p.chmod(0o755)

    def run_setup(self, *args, check=True):
        return subprocess.run(['bash', str(ROOT / 'bootstrap.sh'), *args], env=self.env,
                              cwd='/', text=True, capture_output=True, check=check)

    def test_full_uses_mise_and_only_selected_editor(self):
        self.run_setup('--full', '--editor=cursor', '--extra-extensions')
        log = self.log.read_text()
        self.assertIn('mise -C ' + str(ROOT) + ' install', log)
        self.assertIn('brew install --cask cursor', log)
        self.assertIn('cursor --install-extension vue.volar', log)
        self.assertNotIn('code --install-extension', log)
        self.assertNotIn('windsurf --install-extension', log)
        self.assertNotIn('nodenv', log)
        self.assertEqual((self.home / '.config/mise/conf.d/my-env.toml').read_bytes(),
                         (ROOT / '.mise.toml').read_bytes())

    def test_default_does_not_install_editor(self):
        self.run_setup()
        self.assertNotIn('--install-extension', self.log.read_text())

    def test_legacy_runtime_blocks_before_mutations(self):
        (self.home / '.nodenv').mkdir()
        result = self.run_setup(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Migration required', result.stderr)
        self.assertFalse(self.log.exists())
        self.assertFalse((self.home / '.config').exists())

    def test_existing_mise_config_preserved(self):
        p = self.home / '.config/mise/config.toml'
        p.parent.mkdir(parents=True)
        p.write_text('[tools]\nnode="22"\n')
        result = self.run_setup(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(p.read_text(), '[tools]\nnode="22"\n')
        self.assertFalse(self.log.exists())

    def test_dry_run_no_mutations_even_with_legacy_runtime(self):
        (self.home / '.pyenv').mkdir()
        self.run_setup('--dry-run', '--full', '--editor=windsurf', '--extra-extensions',
                       '--with-python', '--with-npm', '--upgrade')
        self.assertFalse(self.log.exists())
        self.assertFalse((self.home / '.config').exists())

    def test_editor_failure_is_reported(self):
        (self.bin / 'cursor').write_text('#!/bin/sh\nexit 7\n')
        result = self.run_setup('--editor=cursor', check=False)
        self.assertEqual(result.returncode, 7)

    def test_invalid_option_no_mutations(self):
        for args in [('--extra-extensions',), ('--editor=unknown',)]:
            result = self.run_setup(*args, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(self.log.exists())


if __name__ == '__main__':
    unittest.main()
