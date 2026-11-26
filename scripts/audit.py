#!/usr/bin/env python3
"""Read-only comparison; prints package identifiers, never credentials/config contents."""
import json
import pathlib
import re
import shutil
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent


def output(*args):
    return subprocess.check_output(args, text=True).splitlines()


def compare(label, actual, desired, all_installed=None):
    print(f'\n[{label}]')
    print('Installed but unmanaged:', ', '.join(sorted(actual - desired)) or '(none)')
    print('Managed but missing:', ', '.join(sorted(desired - (actual if all_installed is None else all_installed))) or '(none)')


if not shutil.which('brew'):
    raise SystemExit('Homebrew is required')
files = ['Brewfile', 'Brewfile.full', 'Brewfile.optional']
text = '\n'.join((ROOT / name).read_text() for name in files)
formulae = set(re.findall(r'^brew "([^"]+)"', text, re.M))
casks = set(re.findall(r'^cask "([^"]+)"', text, re.M))
casks.update(('visual-studio-code', 'cursor', 'windsurf'))
compare('Homebrew leaves (transitive libraries excluded)', set(output('brew', 'leaves')), formulae, set(output('brew', 'list', '--formula')))
compare('Homebrew casks (includes optional tools)', set(output('brew', 'list', '--cask')), casks)
extensions_file = pathlib.Path.home() / '.vscode/extensions/extensions.json'
if extensions_file.exists():
    installed = {entry['identifier']['id'].lower() for entry in json.loads(extensions_file.read_text())}
    desired = {line for name in ('extensions.txt', 'extensions-extra.txt')
               for line in (ROOT / 'editors' / name).read_text().splitlines()
               if line and not line.startswith('#')}
    compare('VS Code default profile registry', installed, desired)
print('\nRuntimes:')
for tool in ('nodenv', 'pyenv'):
    if shutil.which(tool):
        print(tool + ': ' + ', '.join(output(tool, 'versions', '--bare')))
