"""Failure injection for write-ahead recovery and user-edit protection."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import config_transaction as tx
from setup_runner import atomic_json


class RecoveryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.record = self.root / 'journal.json'
        self.journal = {}
        self.a = self.root / 'a'
        self.a.write_text('original')
        self.a.chmod(0o600)
        self.b = self.root / 'sub/b'

    def save(self):
        atomic_json(self.record, self.journal)

    def changes(self):
        return [(self.a, tx.file_state(b'new a')), (self.b, tx.file_state(b'new b'))]

    def test_failure_restores_existing_and_removes_created(self):
        original_replace = tx.replace
        count = 0
        def fail_after_second(path, state):
            nonlocal count
            original_replace(path, state)
            count += 1
            if count == 2:
                raise OSError('injected write failure')
        with patch.object(tx, 'replace', fail_after_second):
            with self.assertRaises(OSError):
                tx.apply(self.journal, self.save, self.changes())
        self.assertEqual(tx.rollback(self.journal, self.save), [])
        self.assertEqual(self.a.read_text(), 'original')
        self.assertEqual(self.a.stat().st_mode & 0o777, 0o600)
        self.assertFalse(self.b.exists())
        self.assertFalse(self.b.parent.exists())

    def test_crash_after_replace_recovered_from_disk(self):
        original_replace = tx.replace
        def crash(path, state):
            original_replace(path, state)
            raise SystemExit('simulate process loss before journal completion')
        with patch.object(tx, 'replace', crash):
            with self.assertRaises(SystemExit):
                tx.apply(self.journal, self.save, self.changes())
        self.journal = json.loads(self.record.read_text())
        self.assertEqual(self.journal['files'][0]['status'], 'writing')
        self.assertEqual(tx.rollback(self.journal, self.save), [])
        self.assertEqual(self.a.read_text(), 'original')

    def test_crash_before_replace_does_not_delete_original(self):
        with patch.object(tx, 'replace', side_effect=SystemExit('before write')):
            with self.assertRaises(SystemExit):
                tx.apply(self.journal, self.save, self.changes())
        self.journal = json.loads(self.record.read_text())
        self.assertEqual(tx.rollback(self.journal, self.save), [])
        self.assertEqual(self.a.read_text(), 'original')

    def test_user_edit_is_preserved_and_recover_can_retry(self):
        tx.apply(self.journal, self.save, self.changes())
        self.a.write_text('edited by user')
        self.assertEqual(tx.rollback(self.journal, self.save), [str(self.a)])
        self.assertEqual(self.a.read_text(), 'edited by user')
        self.assertFalse(self.b.exists())
        # User resolves the conflict by restoring the expected generated state.
        tx.replace(self.a, self.journal['files'][0]['after'])
        self.assertEqual(tx.rollback(self.journal, self.save), [])
        self.assertEqual(self.a.read_text(), 'original')

    def test_symlink_restored_without_touching_referent(self):
        other = self.root / 'external'
        other.write_text('external contents')
        self.a.unlink()
        self.a.symlink_to(other)
        tx.apply(self.journal, self.save, self.changes())
        self.assertFalse(self.a.is_symlink())
        tx.rollback(self.journal, self.save)
        self.assertTrue(self.a.is_symlink())
        self.assertEqual(other.read_text(), 'external contents')

    def test_nonempty_created_directory_is_kept(self):
        tx.apply(self.journal, self.save, self.changes())
        (self.b.parent / 'user-file').write_text('keep')
        tx.rollback(self.journal, self.save)
        self.assertEqual((self.b.parent / 'user-file').read_text(), 'keep')

    def test_private_journal_permissions(self):
        tx.apply(self.journal, self.save, self.changes())
        self.assertEqual(self.record.stat().st_mode & 0o777, 0o600)
