from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.core.GDT_Object import GDT_Object
from gdo.core.GDT_UInt import GDT_UInt
from gdo.git.GDO_GitRepo import GDO_GitRepo


class git_log(Method):
    """Show the last tracked remote default-branch history."""

    def gdo_method_hidden(self) -> bool:
        return True

    @classmethod
    def gdo_trigger(cls) -> str:
        return 'git.log'

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_Object('repo').table(GDO_GitRepo.table()).not_null().positional(),
            GDT_UInt('limit').initial('10').min(1).max(50),
        ]

    def gdo_execute(self) -> GDT:
        repo = self.param_value('repo')
        local = repo.get_repo()
        head = repo.get_commit_hash()
        if not local or not head:
            return self.reply('msg_git_not_ready', (repo.render_name(),))
        lines = []
        for commit in local.iter_commits(head, max_count=self.param_value('limit')):
            sha = str(commit.hexsha)
            link = repo.get_commit_url(sha) or sha[:10]
            lines.append(f'{sha[:10]} {commit.author.name}: {commit.message.strip()} {link}')
        return self.reply('msg_git_log', (repo.render_name(), '\n'.join(lines) or '-'))
