"""Write-ahead journal for shell configuration; no package uninstall operations."""
import base64
import json
import shlex
import os
from pathlib import Path
import stat
import tempfile


def snapshot(path):
    if path.is_symlink():
        return {'kind': 'symlink', 'link': os.readlink(path)}
    if not path.exists():
        return {'kind': 'absent'}
    if not path.is_file():
        raise RuntimeError('Not a regular file: ' + str(path))
    return {'kind': 'file', 'data': base64.b64encode(path.read_bytes()).decode(),
            'mode': stat.S_IMODE(path.stat().st_mode)}


def file_state(data, mode=0o644):
    return {'kind': 'file', 'data': base64.b64encode(data).decode(), 'mode': mode}


def replace(path, state):
    """Replace the directory entry, never follow an existing destination symlink."""
    if state['kind'] == 'absent':
        path.unlink(missing_ok=True)
        return
    # iTerm2 watches every file in DynamicProfiles: stage outside that directory.
    staging = path.parent.parent if path.parent.name == 'DynamicProfiles' else path.parent
    fd, name = tempfile.mkstemp(prefix='.' + path.name + '.my-env-', dir=staging)
    try:
        with os.fdopen(fd, 'wb') as stream:
            if state['kind'] == 'file':
                stream.write(base64.b64decode(state['data']))
                stream.flush()
                os.fsync(stream.fileno())
                os.fchmod(stream.fileno(), state['mode'])
        if state['kind'] == 'symlink':
            os.unlink(name)
            os.symlink(state['link'], name)
        os.replace(name, path)
    finally:
        if os.path.lexists(name):
            os.unlink(name)


def plan(root, config, zdot, home=None):
    home = Path.home() if home is None else home
    pairs = [(root / '.mise.toml', config / 'mise/conf.d/my-env.toml'),
             (root / 'config/starship.toml', config / 'starship.toml'),
             (root / 'config/zsh/my-env.zsh', config / 'my-env/my-env.zsh'),
             (root / 'config/iterm2/launch-shell.sh', config / 'my-env/launch-shell.sh')]
    pairs += [(p, config / 'fish/conf.d' / p.name)
              for p in sorted((root / 'config/fish/conf.d').glob('*.fish'))]
    result = []
    for source, target in pairs:
        desired = file_state(source.read_bytes())
        # Keep unchanged symlinks too; no need to take ownership of them.
        if target.is_file() and target.read_bytes() == source.read_bytes():
            continue
        result.append((target, desired))
    profile = json.loads((root / 'config/iterm2/profile.json').read_text())
    profile['Profiles'][0]['Command'] = shlex.join(['/bin/sh', str(config / 'my-env/launch-shell.sh')])
    target = home / 'Library/Application Support/iTerm2/DynamicProfiles/my-env.json'
    desired = file_state((json.dumps(profile, indent=2) + '\n').encode())
    if snapshot(target) != desired:
        result.append((target, desired))
    target = zdot / '.zshrc'
    line = '[[ -f "${XDG_CONFIG_HOME:-$HOME/.config}/my-env/my-env.zsh" ]] && source "${XDG_CONFIG_HOME:-$HOME/.config}/my-env/my-env.zsh"'
    old = target.read_bytes() if target.exists() else b''
    if line.encode() not in old.splitlines():
        mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else 0o644
        result.append((target, file_state(old + b'\n' + line.encode() + b'\n', mode)))
    return result


def apply(journal, save, changes):
    journal['config_status'] = 'applying'
    journal['files'] = []
    journal['directories'] = []
    save()
    # Prepare every backup before changing any file. Journal contains private data.
    for path, after in changes:
        journal['files'].append({'path': str(path), 'before': snapshot(path),
                                 'after': after, 'status': 'prepared'})
    save()
    for entry in journal['files']:
        path = Path(entry['path'])
        missing = []
        parent = path.parent
        while not parent.exists():
            missing.append(parent)
            parent = parent.parent
        for directory in reversed(missing):
            journal['directories'].append(str(directory))
            save()  # Record intent before mkdir, so interruption is recoverable.
            directory.mkdir(exist_ok=True)
        if snapshot(path) != entry['before']:
            raise RuntimeError('Configuration changed during setup: ' + str(path))
        entry['status'] = 'writing'
        save()  # WAL: recovery handles interruption before or after os.replace.
        replace(path, entry['after'])
        entry['status'] = 'written'
        save()
    journal['config_status'] = 'applied'
    save()


def rollback(journal, save):
    conflicts = []
    for entry in reversed(journal.get('files', [])):
        if entry['status'] in ('prepared', 'restored'):
            continue
        path = Path(entry['path'])
        try:
            current = snapshot(path)
            if current == entry['before']:
                entry['status'] = 'restored'
            elif current == entry['after']:
                replace(path, entry['before'])
                entry['status'] = 'restored'
            else:
                conflicts.append(str(path))
            save()
        except (OSError, RuntimeError) as error:
            conflicts.append(str(path) + ': ' + str(error))
    for directory in reversed(journal.get('directories', [])):
        try:
            Path(directory).rmdir()  # Empty directories only, never recursive deletion.
        except OSError:
            pass
    journal['config_status'] = 'conflict' if conflicts else 'restored'
    journal['conflicts'] = conflicts
    save()
    return conflicts
