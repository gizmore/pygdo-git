import unittest
import tomllib
from pathlib import Path
from unittest.mock import Mock, patch

from gdo.base.Application import Application
from gdo.base.Render import Mode
from gdo.base.Trans import Trans
from gdo.git.method.git_repos import git_repos
from gdo.git.module_git import module_git


class GitSidebarTest(unittest.TestCase):
    def test_sidebar_uses_existing_repository_list(self):
        page = Mock()
        user = Mock()
        user.is_authenticated.return_value = True
        module = module_git()
        root = Path(__file__).resolve().parents[3]
        labels = tomllib.loads((root / 'gdo/git/lang/git_en.toml').read_text(encoding='utf-8'))
        with patch.object(Application, 'get_current_user', return_value=user), \
             patch.object(Application, 'get_lang_iso', return_value='en'), \
             patch.object(Application, 'get_mode', return_value=Mode.render_html), \
             patch.object(Application, 'PATH', str(root) + '/', create=True), \
             patch.dict(Trans.CACHE, {'en': labels}):
            module.gdo_init_sidebar(page)
            link, = page._left_bar.add_field.call_args.args
            self.assertEqual('GIT Code', link.render_text())
            self.assertEqual('/git.git_repos.html?_lang=en', link.render_href())
            self.assertIs(git_repos, module.get_method_klasses()['git_repos'])

    def test_sidebar_hides_authenticated_route_from_guests(self):
        page = Mock()
        guest = Mock()
        guest.is_authenticated.return_value = False
        with patch.object(Application, 'get_current_user', return_value=guest):
            module_git().gdo_init_sidebar(page)
        page._left_bar.add_field.assert_not_called()
