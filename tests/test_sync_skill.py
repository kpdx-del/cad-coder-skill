"""Simulate published updates with two local Git repositories, never GitHub."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import sync_skill


class SyncTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.remote = Path(tmp.name).resolve() / "published"
        self.target = self.remote.parent / "installed"
        self.remote.mkdir()
        sync_skill.git(self.remote, "init", "-b", "main")
        self.write_commit(self.remote, "one")
        remote = patch.object(sync_skill, "REMOTE", self.remote.as_uri())
        remote.start()
        self.addCleanup(remote.stop)

    def write_commit(self, repo, text):
        (repo / "SKILL.md").write_text(text, encoding="utf-8")
        sync_skill.git(repo, "add", "SKILL.md")
        sync_skill.git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                       "-c", "commit.gpgSign=false", "commit", "-m", text)

    def test_check_is_read_only_and_update_fast_forwards(self):
        self.assertEqual(sync_skill.sync(self.target), 1)
        self.assertFalse(self.target.exists())
        self.assertEqual(sync_skill.sync(self.target, update=True), 0)
        self.write_commit(self.remote, "two")
        self.assertEqual(sync_skill.sync(self.target), 1)
        self.assertEqual((self.target / "SKILL.md").read_text(), "one")
        self.assertEqual(sync_skill.sync(self.target, update=True), 0)
        self.assertEqual((self.target / "SKILL.md").read_text(), "two")
        self.assertEqual(sync_skill.sync(self.target), 0)

    def test_old_origin_migrates_only_after_safe_update(self):
        sync_skill.sync(self.target, update=True)
        legacy = (self.remote.parent / "old-name-not-available").as_uri()
        sync_skill.git(self.target, "remote", "set-url", "origin", legacy)
        self.write_commit(self.remote, "two")
        with patch.object(sync_skill, "LEGACY_REMOTE", legacy):
            self.assertEqual(sync_skill.sync(self.target), 1)
            self.assertEqual(sync_skill.git(self.target, "remote", "get-url", "origin"), legacy)
            self.assertEqual(sync_skill.sync(self.target, update=True), 0)
            self.assertEqual(sync_skill.git(self.target, "remote", "get-url", "origin"), sync_skill.REMOTE)
            self.assertEqual(sync_skill.git(self.target, "rev-parse", "origin/main"),
                             sync_skill.git(self.target, "rev-parse", "HEAD"))
            self.assertEqual((self.target / "SKILL.md").read_text(), "two")

    def test_unrelated_origin_is_rejected(self):
        sync_skill.sync(self.target, update=True)
        other = (self.remote.parent / "unrelated").as_uri()
        sync_skill.git(self.target, "remote", "set-url", "origin", other)
        with self.assertRaisesRegex(ValueError, "Unexpected origin"):
            sync_skill.sync(self.target, update=True)
        self.assertEqual(sync_skill.git(self.target, "remote", "get-url", "origin"), other)

    def test_local_changes_and_local_commits_stop_update(self):
        sync_skill.sync(self.target, update=True)
        self.write_commit(self.remote, "two")
        local = self.target / "SKILL.md"
        local.write_text("draft", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Local changes"):
            sync_skill.sync(self.target, update=True)
        self.assertEqual(local.read_text(), "draft")
        self.write_commit(self.target, "personal")
        with self.assertRaisesRegex(ValueError, "Local commits"):
            sync_skill.sync(self.target, update=True)
        self.assertEqual(local.read_text(), "personal")

    def test_edit_during_fetch_blocks_the_merge(self):
        sync_skill.sync(self.target, update=True)
        self.write_commit(self.remote, "two")
        git = sync_skill.git

        def edit_after_fetch(folder, *args):
            result = git(folder, *args)
            if args[0] == "fetch":
                (folder / "notes.md").write_text("new", encoding="utf-8")
            return result

        with patch.object(sync_skill, "git", edit_after_fetch):
            with self.assertRaisesRegex(ValueError, "Local changes"):
                sync_skill.sync(self.target, update=True)
        self.assertEqual((self.target / "SKILL.md").read_text(), "one")

    def test_unmanaged_folder_and_untracked_files_are_preserved(self):
        self.target.mkdir()
        with self.assertRaisesRegex(ValueError, "Unmanaged"):
            sync_skill.sync(self.target, update=True)
        self.assertEqual(list(self.target.iterdir()), [])
        other = self.target / "child"
        sync_skill.sync(other, update=True)
        note = other / "notes.md"
        note.write_text("personal", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Local changes"):
            sync_skill.sync(other, update=True)
        self.assertEqual(note.read_text(), "personal")
