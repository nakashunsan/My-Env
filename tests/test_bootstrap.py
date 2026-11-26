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
        for name in ('brew', 'mise', 'code', 'cursor', 'windsurf'):
            p = self.bin / name
            p.write_text('#!/bin/sh\nprintf "%s\\n" "' + name + ' $*" >> "$LOG"\n')
            p.chmod(0o755)
        xcode = self.bin / 'xcode-select'
        xcode.write_text('#!/bin/sh\n[ "$1" = "-p" ] && exit 0\nprintf "%s\n" "xcode-select $*" >> "$LOG"\n')
        xcode.chmod(0o755)

    def run_setup(self, *args, check=True):
        return subprocess.run(['bash', str(ROOT / 'bootstrap.sh'), *args], env=self.env,
                              cwd='/', text=True, capture_output=True, check=check)

    def test_missing_clt_opens_installer_and_stops_before_packages(self):
        (self.bin / 'xcode-select').write_text('#!/bin/sh\n[ "$1" = "-p" ] && exit 1\nprintf "%s\n" "xcode-select $*" >> "$LOG"\n')
        result = self.run_setup(check=False)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.log.read_text(), 'xcode-select --install\n')
        self.assertFalse((self.home / '.local/state/my-env/runs').exists())
        self.assertIn('rerun', result.stdout)

    def test_missing_clt_dry_run_never_opens_installer(self):
        (self.bin / 'xcode-select').write_text('#!/bin/sh\n[ "$1" = "-p" ] && exit 1\nprintf "%s\n" "xcode-select $*" >> "$LOG"\n')
        result = self.run_setup('--dry-run')
        self.assertIn('xcode-select --install', result.stdout)
        self.assertFalse(self.log.exists())
        self.assertFalse((self.home / '.local').exists())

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


    def test_resume_after_editor_failure_and_config_last(self):
        import json
        (self.bin / 'cursor').write_text('#!/bin/sh\nexit 7\n')
        result = self.run_setup('--editor=cursor', check=False)
        self.assertEqual(result.returncode, 7)
        self.assertFalse((self.home / '.zshrc').exists())
        self.assertFalse((self.home / '.config/starship.toml').exists())
        record = next((self.home / '.local/state/my-env/runs').glob('*/journal.json'))
        self.assertEqual(json.loads(record.read_text())['status'], 'failed')
        (self.bin / 'cursor').write_text('#!/bin/sh\nprintf "%s\n" "cursor $*" >> "$LOG"\n')
        self.run_setup('--resume', record.parent.name)
        self.assertEqual(json.loads(record.read_text())['status'], 'complete')
        self.assertTrue((self.home / '.zshrc').exists())

    def test_unfinished_run_blocks_new_run(self):
        (self.bin / 'cursor').write_text('#!/bin/sh\nexit 7\n')
        self.run_setup('--editor=cursor', check=False)
        result = self.run_setup(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Unfinished run', result.stderr)

    def test_recovery_keeps_packages_and_is_repeatable(self):
        import json
        self.run_setup()
        record = next((self.home / '.local/state/my-env/runs').glob('*/journal.json'))
        before = self.log.read_text()
        self.run_setup('--recover', record.parent.name)
        self.assertEqual(self.log.read_text(), before)
        self.assertFalse((self.home / '.zshrc').exists())
        self.assertFalse((self.home / '.config/starship.toml').exists())
        self.assertEqual(json.loads(record.read_text())['status'], 'recovered')
        self.run_setup('--recover', record.parent.name)



    def test_config_failure_triggers_automatic_rollback(self):
        import json, sys
        config = self.home / '.config'
        config.mkdir()
        theme = config / 'starship.toml'
        theme.write_text('# original theme\n')
        code = """
import sys
sys.path.insert(0, sys.argv[1])
import setup_runner, config_transaction
original = config_transaction.replace
count = 0
def failing(path, state):
    global count
    original(path, state)
    count += 1
    if count == 2:
        raise OSError('injected disk write error')
config_transaction.replace = failing
sys.argv = ['setup_runner.py', '--config-only']
sys.exit(setup_runner.main())
"""
        result = subprocess.run([sys.executable, '-B', '-c', code, str(ROOT / 'scripts')],
                                env=self.env, cwd='/', capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(theme.read_text(), '# original theme\n')
        self.assertFalse((config / 'mise/conf.d/my-env.toml').exists())
        record = next((self.home / '.local/state/my-env/runs').glob('*/journal.json'))
        state = json.loads(record.read_text())
        self.assertEqual(state['status'], 'failed')
        self.assertEqual(state['config_status'], 'restored')
        self.assertIn('--resume', result.stderr)

    def test_sigkill_then_recovery_in_new_process(self):
        import json, sys
        code = """
import os, signal, sys
sys.path.insert(0, sys.argv[1])
import setup_runner, config_transaction
original = config_transaction.replace
def crash(path, state):
    original(path, state)
    os.kill(os.getpid(), signal.SIGKILL)
config_transaction.replace = crash
sys.argv = ['setup_runner.py', '--config-only']
setup_runner.main()
"""
        result = subprocess.run([sys.executable, '-B', '-c', code, str(ROOT / 'scripts')],
                                env=self.env, cwd='/', capture_output=True, text=True)
        self.assertEqual(result.returncode, -9)
        record = next((self.home / '.local/state/my-env/runs').glob('*/journal.json'))
        self.assertEqual(json.loads(record.read_text())['status'], 'running')
        self.assertTrue((self.home / '.config/mise/conf.d/my-env.toml').exists())
        self.run_setup('--recover', record.parent.name)
        self.assertFalse((self.home / '.config/mise/conf.d/my-env.toml').exists())
        self.assertEqual(json.loads(record.read_text())['status'], 'recovered')

    def test_concurrent_run_refused(self):
        import fcntl
        parent = self.home / '.local/state/my-env'
        parent.mkdir(parents=True)
        with (parent / 'setup.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = self.run_setup(check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn('Another My-Env', result.stderr)
        self.assertFalse(self.log.exists())


if __name__ == '__main__':
    unittest.main()
