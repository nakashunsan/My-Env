#!/usr/bin/env python3
"""Persistent setup journal, cooperative locking, recovery and convergent resume."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid
from datetime import datetime, timezone

from config_transaction import apply, plan, rollback

ROOT = Path(__file__).resolve().parents[1]
LOCK_FD = None


def atomic_json(path, data):
    fd, temp = tempfile.mkstemp(prefix='.journal-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(data, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def context():
    home = Path.home()
    return {key: str(Path(value).absolute()) for key, value in {
        'home': str(home), 'config': os.getenv('XDG_CONFIG_HOME', str(home / '.config')),
        'data': os.getenv('XDG_DATA_HOME', str(home / '.local/share')),
        'state': os.getenv('XDG_STATE_HOME', str(home / '.local/state')),
        'zdot': os.getenv('ZDOTDIR', str(home)),
    }.items()}


def fingerprint():
    digest = hashlib.sha256()
    files = [ROOT / name for name in ('.mise.toml', 'Brewfile', 'Brewfile.full',
                                     'requirements.txt', 'install-editor-extensions.sh')]
    for directory in ('scripts', 'config', 'editors', 'manifests'):
        files += [p for p in (ROOT / directory).rglob('*')
                  if p.is_file() and '__pycache__' not in p.parts]
    for path in sorted(files):
        digest.update(str(path.relative_to(ROOT)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def execute(command):
    print('+ ' + shlex.join([str(x) for x in command]), flush=True)
    subprocess.run([str(x) for x in command], check=True,
                   pass_fds=() if LOCK_FD is None else (LOCK_FD,))


def commands(options, ctx):
    result = []
    def add(name, *args):
        result.append((name, list(args)))
    if options['config_only']:
        return result
    add('homebrew-bootstrap', 'bash', ROOT / 'scripts/install-homebrew.sh')
    if options['upgrade']:
        add('brew-update', 'brew', 'update')
    flags = '--upgrade' if options['upgrade'] else '--no-upgrade'
    add('brew-base', 'brew', 'bundle', 'install', '--file=' + str(ROOT / 'Brewfile'), flags)
    if options['full']:
        add('brew-full', 'brew', 'bundle', 'install', '--file=' + str(ROOT / 'Brewfile.full'), flags)
    add('mise-trust', 'mise', 'trust', ROOT / '.mise.toml')
    add('mise-install', 'mise', '-C', ROOT, 'install')
    add('verify-node', 'mise', '-C', ROOT, 'exec', '--', 'node', '--version')
    add('verify-python', 'mise', '-C', ROOT, 'exec', '--', 'python', '--version')
    if options['with_python']:
        venv = Path(ctx['data']) / 'my-env/venv'
        add('python-venv', 'mise', '-C', ROOT, 'exec', '--', 'python', '-m', 'venv', venv)
        add('python-packages', venv / 'bin/python', '-m', 'pip', 'install', '-r', ROOT / 'requirements.txt')
        add('verify-python-packages', venv / 'bin/python', '-m', 'pip', 'check')
    if options['with_npm']:
        for package in (ROOT / 'manifests/npm.txt').read_text().splitlines():
            if package and not package.startswith('#'):
                add('npm:' + package, 'mise', '-C', ROOT, 'exec', '--', 'npm', 'install', '--global', package)
    if options['editor'] != 'none':
        cask = {'code': 'visual-studio-code', 'cursor': 'cursor', 'windsurf': 'windsurf'}[options['editor']]
        add('editor-app', 'brew', 'install', '--cask', cask)
        args = ['bash', ROOT / 'install-editor-extensions.sh', '--editor=' + options['editor']]
        if options['extra_extensions']:
            args.append('--extra')
        add('editor-extensions', *args)
    return result


def prerequisites(config_only):
    execute(['bash', ROOT / 'scripts/check-runtime-migration.sh'])
    if config_only:
        return
    if sys.platform != 'darwin':
        raise RuntimeError('macOS only')
    execute(['xcode-select', '-p'])
    refresh_homebrew_path()


def refresh_homebrew_path():
    if not shutil.which('brew'):
        for prefix in ('/opt/homebrew', '/usr/local'):
            if os.access(Path(prefix, 'bin/brew'), os.X_OK):
                os.environ['PATH'] = prefix + '/bin:' + prefix + '/sbin:' + os.environ['PATH']
                break


def main():
    global LOCK_FD
    if sys.version_info < (3, 9):
        raise RuntimeError("Python 3.9+ required; install Command Line Tools first.")
    parser = argparse.ArgumentParser(description=__doc__)
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument('--light', action='store_true')
    profile.add_argument('--full', action='store_true')
    for arg in ('dry-run', 'upgrade', 'with-python', 'with-npm', 'extra-extensions', 'config-only'):
        parser.add_argument('--' + arg, action='store_true')
    parser.add_argument('--editor', choices=('none', 'code', 'cursor', 'windsurf'), default='none')
    recovery = parser.add_mutually_exclusive_group()
    recovery.add_argument('--resume', metavar='RUN_ID')
    recovery.add_argument('--recover', metavar='RUN_ID')
    args = parser.parse_args()
    options = {k: v for k, v in vars(args).items() if k not in ('resume', 'recover', 'dry_run', 'light')}
    ctx = context()
    runs = Path(ctx['state']) / 'my-env/runs'
    run_id = args.resume or args.recover
    journal = None
    if run_id:
        if Path(run_id).name != run_id or run_id in ('.', '..'):
            parser.error('Use the run ID, not a path.')
        if len(sys.argv) != 3:
            parser.error('--resume / --recover must be used alone; stored options are reused.')
        path = runs / run_id / 'journal.json'
        journal = json.loads(path.read_text())
        if journal['context'] != ctx:
            raise RuntimeError('HOME/XDG/ZDOTDIR differ from the original run.')
        options = journal['options']
    if options['extra_extensions'] and options['editor'] == 'none':
        parser.error('--extra-extensions requires --editor=code|cursor|windsurf')
    if args.dry_run:
        for _, command in commands(options, ctx):
            print('+ ' + shlex.join([str(x) for x in command]))
        for target, _ in plan(ROOT, Path(ctx['config']), Path(ctx['zdot']), Path(ctx['home'])):
            print('Install (transactional): ' + str(target))
        return 0
    # Preflight new executions before creating state. Recovery bypasses migration checks.
    if not run_id:
        prerequisites(options['config_only'])
    runs.mkdir(parents=True, exist_ok=True, mode=0o700)
    with open(runs.parent / 'setup.lock', 'a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            LOCK_FD = lock.fileno()
        except BlockingIOError:
            raise RuntimeError('Another My-Env setup/recovery is running.')
        if run_id:
            journal = json.loads(path.read_text())  # Reload under lock.
        for other in runs.glob('*/journal.json'):
            if run_id and other == path:
                continue
            state = json.loads(other.read_text())
            if state['status'] in ('running', 'failed', 'recovery-conflict'):
                raise RuntimeError('Unfinished run ' + other.parent.name + '; use --resume or --recover first.')
        if not run_id:
            run_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-') + uuid.uuid4().hex[:8]
            directory = runs / run_id
            directory.mkdir(mode=0o700)
            path = directory / 'journal.json'
            journal = {'id': run_id, 'status': 'running', 'context': ctx, 'options': options,
                       'fingerprint': fingerprint(), 'steps': [], 'files': [], 'directories': [],
                       'config_status': 'not-started'}
        def save():
            atomic_json(path, journal)
        def restore():
            conflicts = rollback(journal, save)
            if conflicts:
                print('Preserved modified files; recovery needs review:\n' + '\n'.join(conflicts), file=sys.stderr)
            return conflicts
        if args.recover:
            conflicts = restore()
            journal['status'] = 'recovery-conflict' if conflicts else 'recovered'
            save()
            print('Recovery record: ' + str(path))
            print('Installed packages, runtimes and extensions were retained.')
            return 1 if conflicts else 0
        if args.resume:
            if journal['status'] == 'complete':
                print('Run already complete: ' + run_id)
                return 0
            if journal['fingerprint'] != fingerprint():
                raise RuntimeError('Repository changed. Recover this run, then start a new setup.')
            if restore():
                journal['status'] = 'recovery-conflict'
                save()
                return 1
            prerequisites(options['config_only'])
        journal['status'] = 'running'
        save()
        print('Run: ' + run_id + '\nJournal: ' + str(path), flush=True)
        current = None
        try:
            # Reconcile package state on resume, rather than trusting a stale completion flag.
            # Completed brew upgrades are not repeated; installation repairs use --no-upgrade.
            completed = {s['name'] for s in journal['steps'] if s['status'] == 'complete'}
            for name, command in commands(options, ctx):
                if args.resume and name == 'brew-update' and name in completed:
                    continue
                if args.resume and name.startswith('brew-') and name in completed:
                    command = ['--no-upgrade' if str(x) == '--upgrade' else x for x in command]
                current = {'name': name, 'command': [str(x) for x in command], 'status': 'running'}
                journal['steps'].append(current)
                save()
                execute(command)
                if name == 'homebrew-bootstrap':
                    refresh_homebrew_path()
                    if not shutil.which('brew'):
                        raise RuntimeError('Homebrew installer finished but brew was not found. Review the installer output.')
                current['status'] = 'complete'
                save()
            current = None
            apply(journal, save, plan(ROOT, Path(ctx['config']), Path(ctx['zdot']), Path(ctx['home'])))
            journal['status'] = 'complete'
            save()
            print('Setup complete. Open iTerm2 > Profiles > My-Env (Gruvbox) for the font, colors and fish shell.')
            print('Recovery record: ' + str(path))
            return 0
        except (Exception, KeyboardInterrupt) as error:
            if current:
                current['status'] = 'failed'
            journal['error'] = str(error) or type(error).__name__
            journal['status'] = 'failed'
            save()
            if restore():
                journal['status'] = 'recovery-conflict'
            save()
            print('Setup failed: ' + journal['error'], file=sys.stderr)
            print('Packages/runtimes/extensions already installed are retained. See steps in ' + str(path), file=sys.stderr)
            print('Resume: bash ' + shlex.quote(str(ROOT / 'bootstrap.sh')) + ' --resume ' + run_id, file=sys.stderr)
            print('Recover: bash ' + shlex.quote(str(ROOT / 'bootstrap.sh')) + ' --recover ' + run_id, file=sys.stderr)
            return error.returncode if isinstance(error, subprocess.CalledProcessError) else 1


if __name__ == '__main__':
    def interrupted(signum, frame):
        raise KeyboardInterrupt('Signal ' + str(signum))
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    try:
        sys.exit(main())
    except (Exception, KeyboardInterrupt) as error:
        print(str(error) or type(error).__name__, file=sys.stderr)
        sys.exit(1)
