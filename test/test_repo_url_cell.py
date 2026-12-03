import unittest
from unittest.mock import Mock, patch

from gdo.base.Application import Application
from gdo.base.Render import Mode
from gdo.base.Trans import Trans
from gdo.core.GDT_String import GDT_String
from gdo.git.GDO_GitRepo import GDO_GitRepo
from gdo.git.method.git_repos import GDT_RepoURLCell, git_repos


class RepoURLCellTest(unittest.TestCase):
    def render(self, remote, name='pygdo'):
        repo = GDO_GitRepo().vals({'repo_name': name, 'repo_url': remote})
        with patch.object(Application, 'get_lang_iso', return_value='en'), \
             patch.object(Application, 'get_mode', return_value=Mode.render_html), \
             patch.dict(Trans.CACHE, {'en': {'%s': '%s'}}):
            return GDT_RepoURLCell('repo_url').gdo(repo).render_cell()

    def test_https_and_ssh_remotes_link_with_the_repo_name(self):
        for remote in ('https://github.com/gizmore/pygdo.git', 'git@github.com:gizmore/pygdo.git'):
            with self.subTest(remote=remote):
                result = self.render(remote)
                self.assertIn('href="https://github.com/gizmore/pygdo"', result)
                self.assertIn('pygdo</span></a>', result)

    def test_no_link_for_local_paths_or_urls_with_credentials(self):
        for remote in ('../repos/pygdo', '/srv/git/pygdo', 'https://user:token@example.test/pygdo'):
            with self.subTest(remote=remote):
                self.assertEqual('pygdo', self.render(remote))

    def test_table_overrides_only_repo_url(self):
        columns = {name: GDT_String(name) for name in ('repo_name', 'repo_url')}
        repo = Mock(columns=Mock(return_value=columns))
        with patch.object(git_repos, 'gdo_table', return_value=repo), \
             patch.object(Application, 'get_lang_iso', return_value='en'), \
             patch.object(Application, 'get_mode', return_value=Mode.render_html):
            headers = {field.get_name(): field for field in git_repos().gdo_table_headers()}
        self.assertIsInstance(headers['repo_url'], GDT_RepoURLCell)
        self.assertIsNot(headers['repo_url'], columns['repo_url'])
        self.assertIs(headers['repo_name'], columns['repo_name'])
