import tempfile
import unittest
from pathlib import Path
from urllib.error import URLError
from unittest.mock import patch

from git import Actor, Repo

from gdo.base.Application import Application
from gdo.date.Time import Time
from gdo.git.GDT_GitProvider import GDT_GitProvider
from gdo.git.GDO_GitRepo import GDO_GitRepo


class FetchActivityTest(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        origin = Repo.init(root / 'origin', bare=True, initial_branch='main')
        self.writer = Repo.init(root / 'writer', initial_branch='main')
        self.writer.create_remote('origin', origin.working_dir)
        self.initial = self.commit(self.writer, 'start')
        self.writer.git.push('origin', 'main')
        self.watcher = Repo.clone_from(origin.working_dir, root / 'watcher')
        self.enterContext(patch.object(GDO_GitRepo, 'ensure_safe_directory'))
        self.baseline = self.scan(None)

    @staticmethod
    def commit(repo, message):
        # A standard input fixture, written only in the temporary repo.
        path = Path(repo.working_tree_dir) / 'log.txt'
        path.write_text(message)
        repo.git.add('log.txt')
        actor = Actor('Test', 'test@example.invalid')
        return repo.index.commit(message, author=actor, committer=actor).hexsha

    def scan(self, previous):
        return GDO_GitRepo._fetch_and_scan(self.watcher.working_dir, previous)

    def test_baseline_is_quiet_and_does_not_count_alias(self):
        self.assertEqual({'main': self.initial}, self.baseline.heads)
        self.assertEqual(0, self.baseline.count)
        self.assertEqual((), self.baseline.new_branches)
        self.assertIsNone(self.baseline.commit)

    def test_fetch_tracks_new_branches_and_dedupes_commits_without_touching_checkout(self):
        local = self.commit(self.watcher, 'local only')
        worktree = Path(self.watcher.working_tree_dir) / 'log.txt'
        worktree.write_text('uncommitted local edit')
        remote = self.commit(self.writer, 'first remote advance')
        self.writer.git.push('origin', 'main')
        self.writer.git.branch('feature/started')
        self.writer.git.push('origin', 'feature/started')
        activity = self.scan(self.baseline.heads)
        self.assertEqual(('feature/started',), activity.new_branches)
        self.assertEqual((1, remote, remote), (activity.count, activity.commit.hash, activity.commit_hash))
        self.assertEqual(local, self.watcher.head.commit.hexsha)
        self.assertEqual('uncommitted local edit', worktree.read_text())
        repeat = self.scan(activity.heads)
        self.assertEqual((0, ()), (repeat.count, repeat.new_branches))

        self.writer.git.checkout('feature/started')
        branch_commit = self.commit(self.writer, 'feature follow-up')
        self.writer.git.push('origin', 'feature/started')
        feature = self.scan(activity.heads)
        self.assertEqual((1, branch_commit, remote), (feature.count, feature.commit.hash, feature.commit_hash))

    def test_force_push_establishes_quiet_baseline(self):
        self.commit(self.writer, 'first remote advance')
        self.writer.git.push('origin', 'main')
        first = self.scan(self.baseline.heads)
        self.writer.git.reset('--hard', self.initial)
        rewritten = self.commit(self.writer, 'replacement')
        self.writer.git.push('--force', 'origin', 'main')
        second = self.scan(first.heads)
        self.assertEqual((0, rewritten), (second.count, second.commit_hash))
        later = self.commit(self.writer, 'normal advance')
        self.writer.git.push('origin', 'main')
        third = self.scan(second.heads)
        self.assertEqual((1, later), (third.count, third.commit.hash))


class PullRequestBaselineTest(unittest.TestCase):
    def test_api_failure_defers_next_attempt_without_establishing_baseline(self):
        state = {}
        repo = object.__new__(GDO_GitRepo)
        with (patch.object(repo, 'gdo_val', side_effect=state.get),
              patch.object(repo, 'save_val', side_effect=state.__setitem__),
              patch.object(repo, 'get_provider', return_value=GDT_GitProvider.GITHUB),
              patch.object(repo, 'render_name', return_value='test'),
              patch.object(repo, '_fetch_pull_requests', side_effect=URLError('offline')) as fetch,
              patch('gdo.git.GDO_GitRepo.Logger.warning'),
              patch.object(Application, 'TIME', 100000, create=True),
              patch.object(Time, 'get_date', return_value='1970-01-02 03:46:40.000000')):
            self.assertEqual([], repo.check_pull_requests())
            self.assertEqual([], repo.check_pull_requests())
        fetch.assert_called_once()
        self.assertIn('repo_pr_checked', state)
        self.assertNotIn('repo_pr_ready', state)
