import tomllib
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from gdo.base.Application import Application
from gdo.base.Render import Mode
from gdo.base.Trans import Trans, t
from gdo.git.GDO_GitRepo import GDO_GitRepo
from gdo.git.method.git_repos import git_repos


class RepoI18nTest(unittest.TestCase):
    def test_table_headers_and_generic_provider_follow_request_language(self):
        root = Path(__file__).resolve().parents[2]
        locales = {'en': {}, 'de': {}}
        for lang, values in locales.items():
            for module in ('core', 'net', 'table', 'git'):
                path = root / module / 'lang' / f'{module}_{lang}.toml'
                if path.exists():
                    values.update(tomllib.loads(path.read_text(encoding='utf-8')))
        with patch.object(Trans, 'EN', locales['en']), patch.dict(Trans.CACHE, locales), \
             patch.object(Application, 'get_mode', return_value=Mode.render_html), \
             patch('gdo.core.GDO_User.GDO_User.table', return_value=Mock()), \
             patch.object(Application, 'get_lang_iso', return_value='en') as lang:
            repo = GDO_GitRepo()
            columns = {field.get_name(): field for field in repo.gdo_columns()}
            provider = columns['repo_provider'].val('generic')
            with patch.object(git_repos, 'gdo_table', return_value=Mock(columns=Mock(return_value=columns))), \
                 patch.object(git_repos, 'gdo_module', return_value=Mock(get_name='git')):
                method = git_repos()
                for iso, expected in (
                    ('en', ['ID', 'Name', 'URL', 'Git provider', 'Latest commit', 'Commits',
                            'Checkout ready since', 'Last checked', 'Last changed', 'PR tracking since',
                            'Created at', 'Created by']),
                    ('de', ['ID', 'Name', 'URL', 'Git-Anbieter', 'Letzter Commit', 'Commits',
                            'Checkout bereit seit', 'Zuletzt geprüft', 'Zuletzt geändert', 'PR-Überwachung seit',
                            'Erstellt am', 'Erstellt von']),
                ):
                    with self.subTest(iso=iso):
                        lang.return_value = iso
                        self.assertEqual(expected, [field.render_label() for field in method.gdo_table_headers()])
                        self.assertEqual(locales[iso]['mt_git_git_repos'], method.gdo_render_title())
                        self.assertEqual(locales[iso]['git_provider_generic'], provider.render_cell())
                        self.assertEqual(locales[iso]['btn_clear_table_filters'], t('btn_clear_table_filters'))
