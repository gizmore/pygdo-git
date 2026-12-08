import re
from urllib.parse import urlsplit

from gdo.base.GDO import GDO
from gdo.base.GDT import GDT
from gdo.base.Query import Query
from gdo.base.Util import html
from gdo.core.GDT_Bool import GDT_Bool
from gdo.core.GDT_String import GDT_String
from gdo.git.GDO_GitRepo import GDO_GitRepo
from gdo.table.MethodQueryTable import MethodQueryTable
from gdo.ui.GDT_Link import GDT_Link


class GDT_RepoURLCell(GDT_String):
    def render_cell(self) -> str:
        repo = self.get_gdo()
        name = repo.get_repo_name()
        remote = repo.get_url()
        if not (remote.startswith(('http://', 'https://', 'ssh://'))
                or re.fullmatch(r'(?:[^\s/@:]+@[^\s/:]+|[^\s/:]+\.[^\s/:]+):[^\s]+', remote)):
            return html(name)
        url = repo.get_web_url()
        try:
            parts = urlsplit(url)
            if (parts.scheme in ('http', 'https') and parts.hostname and parts.username is None
                    and '\\' not in url and not any(ord(ch) <= 32 or ord(ch) == 127 for ch in url)):
                return GDT_Link().href(url).text_raw(name).render_cell()
        except ValueError:
            pass
        return html(name)


class git_repos(MethodQueryTable):

    def gdo_needs_authentication(self) -> bool:
        return True

    def gdo_method_hidden(self) -> bool:
        return True

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'git.repos'

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_Bool('watched').initial('0'),
        ]

    def gdo_table(self) -> GDO:
        return GDO_GitRepo.table()

    def gdo_table_headers(self) -> list[GDT]:
        return [GDT_RepoURLCell('repo_url').label('url') if field.get_name() == 'repo_url' else field
                for field in super().gdo_table_headers() if not field.is_hidden()]

    def gdo_table_query(self) -> Query:
        query = super().gdo_table_query()
        if self.param_value('watched'):
            query.where('1')
        return query
