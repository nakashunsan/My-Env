"""Run the Homebrew launcher with simulated download/installer, never the real one."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class HomebrewTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.marker = self.root / 'installer-ran'
        self.env = dict(os.environ, PATH=str(self.bin), TMPDIR=str(self.root), MARKER=str(self.marker))
        for name in ('mktemp', 'rm'):
            (self.bin / name).symlink_to('/usr/bin/' + name if name == 'mktemp' else '/bin/rm')
        # Isolate fixed Homebrew prefixes from the real machine for this fixture.
        source = (ROOT / 'scripts/install-homebrew.sh').read_text()
        source = source.replace('/opt/homebrew/bin/brew', str(self.root / 'apple/bin/brew'))
        source = source.replace('/usr/local/bin/brew', str(self.root / 'intel/bin/brew'))
        self.script = self.root / 'install.sh'
        self.script.write_text(source)

    def executable(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        path.chmod(0o755)

    def run_installer(self):
        return subprocess.run(['/bin/bash', str(self.script)], env=self.env,
                              capture_output=True, text=True)

    def test_missing_brew_downloads_then_runs_installer(self):
        self.executable(self.bin / 'curl', '''#!/bin/bash
for arg in "$@"; do output=$arg; done
printf '#!/bin/bash\nprintf "installed" > "$MARKER"\n' > "$output"
''')
        result = self.run_installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.marker.read_text(), 'installed')
        self.assertEqual(list(self.root.glob('my-env-homebrew.*')), [])

    def test_failed_download_does_not_execute_partial_script(self):
        self.executable(self.bin / 'curl', '''#!/bin/bash
for arg in "$@"; do output=$arg; done
printf '#!/bin/bash\nprintf "partial" > "$MARKER"\n' > "$output"
exit 22
''')
        result = self.run_installer()
        self.assertEqual(result.returncode, 22)
        self.assertFalse(self.marker.exists())
        self.assertEqual(list(self.root.glob('my-env-homebrew.*')), [])

    def test_existing_brew_in_path_is_not_reinstalled(self):
        self.executable(self.bin / 'brew', '#!/bin/bash\nexit 0\n')
        self.assertEqual(self.run_installer().returncode, 0)
        self.assertFalse(self.marker.exists())

    def test_existing_brew_outside_path_is_not_reinstalled(self):
        self.executable(self.root / 'apple/bin/brew', '#!/bin/bash\nexit 0\n')
        self.assertEqual(self.run_installer().returncode, 0)
        self.assertFalse(self.marker.exists())
