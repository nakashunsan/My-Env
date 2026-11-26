"""Exercise migration safety using a temporary HOME, never the user's shell files."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstallConfigTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.config = self.home / 'custom-config'
        self.state = self.home / 'custom-state'
        self.zdot = self.home / 'zsh'
        self.env = dict({k: v for k, v in os.environ.items()
                         if not k.startswith(('MISE_', 'PYENV_', 'NODENV_', 'XDG_', 'ZDOTDIR'))}, HOME=str(self.home), XDG_CONFIG_HOME=str(self.config),
                        XDG_STATE_HOME=str(self.state), ZDOTDIR=str(self.zdot))
        self.config.mkdir()
        self.zdot.mkdir()
        (self.config / 'starship.toml').write_text('# existing theme\n')
        (self.zdot / '.zshrc').write_text('# existing zsh\n')
        (self.config / 'fish').mkdir()
        (self.config / 'fish/config.fish').write_text('# existing fish\n')

    def run_install(self, *args):
        return subprocess.run(['bash', str(ROOT / 'scripts/install-config.sh'), *args],
                              env=self.env, cwd='/', capture_output=True, text=True, check=True)

    def snapshot(self):
        return {str(p.relative_to(self.home)): p.read_bytes()
                for p in self.home.rglob('*') if p.is_file()}

    def test_dry_run_is_read_only(self):
        before = self.snapshot()
        self.run_install('--dry-run')
        self.assertEqual(before, self.snapshot())

    def test_backup_preservation_and_idempotence(self):
        self.run_install()
        self.assertEqual((self.config / 'fish/config.fish').read_text(), '# existing fish\n')
        self.assertEqual((self.config / 'starship.toml').read_bytes(),
                         (ROOT / 'config/starship.toml').read_bytes())
        zshrc = (self.zdot / '.zshrc').read_text()
        self.assertTrue(zshrc.startswith('# existing zsh\n'))
        self.assertEqual(zshrc.count('&& source'), 1)
        import json, base64
        records = list((self.state / 'my-env/runs').glob('*/journal.json'))
        self.assertEqual(len(records), 1)
        record = json.loads(records[0].read_text())
        previous = {Path(e['path']).name: e['before'] for e in record['files']}
        self.assertEqual(base64.b64decode(previous['starship.toml']['data']), b'# existing theme\n')
        self.assertEqual(base64.b64decode(previous['.zshrc']['data']), b'# existing zsh\n')
        before = {p: v for p, v in self.snapshot().items() if not p.startswith('custom-state/')}
        self.run_install()
        after = {p: v for p, v in self.snapshot().items() if not p.startswith('custom-state/')}
        self.assertEqual(before, after)

    def test_managed_symlink_target_is_not_overwritten(self):
        target = self.home / 'outside-theme.toml'
        target.write_text('# external theme\n')
        (self.config / 'starship.toml').unlink()
        (self.config / 'starship.toml').symlink_to(target)
        self.run_install()
        self.assertEqual(target.read_text(), '# external theme\n')
        self.assertFalse((self.config / 'starship.toml').is_symlink())


if __name__ == '__main__':
    unittest.main()
