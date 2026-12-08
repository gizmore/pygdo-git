from gdo.base.GDO import GDO
from gdo.base.GDT import GDT
from gdo.base.Render import Render
from gdo.base.Trans import Trans, tiso
from gdo.core.GDO_Channel import GDO_Channel
from gdo.core.GDO_User import GDO_User
from gdo.core.GDT_AutoInc import GDT_AutoInc
from gdo.core.GDT_Channel import GDT_Channel
from gdo.core.GDT_Creator import GDT_Creator
from gdo.core.GDT_Object import GDT_Object
from gdo.core.GDT_Unique import GDT_Unique
from gdo.core.GDT_User import GDT_User
from gdo.date.GDT_Created import GDT_Created
from gdo.git.GDO_GitRepo import GDO_GitRepo
from gdo.git.GDT_RepoUpdate import GDT_RepoUpdate
from gdo.git.GDO_GitPullRequest import GDO_GitPullRequest


class GDO_GitAbo(GDO):

    def gdo_columns(self) -> list[GDT]:
        return [
            GDT_AutoInc('gra_id'),
            GDT_Object('gra_repo').table(GDO_GitRepo.table()).not_null().cascade_delete(),
            GDT_User('gra_user'),
            GDT_Channel('gra_channel'),
            GDT_Created('gra_created'),
            GDT_Creator('gra_creator'),
            GDT_Unique('unique_user').unique_columns('gra_user', 'gra_repo'),
            GDT_Unique('unique_chan').unique_columns('gra_channel', 'gra_repo'),
        ]

    def get_user(self) -> GDO_User:
        return self.gdo_value('gra_user')

    def get_channel(self) -> GDO_Channel:
        return self.gdo_value('gra_channel')

    def get_user_abo(self, repo: GDO_GitRepo, user: GDO_User) -> 'GDO_GitAbo':
        return self.table().get_by_vals({'gra_user': user.get_id(), 'gra_repo': repo.get_id()})

    def get_channel_abo(self, repo: GDO_GitRepo, channel: GDO_Channel) -> 'GDO_GitAbo':
        return self.table().get_by_vals({'gra_channel': channel.get_id(), 'gra_repo': repo.get_id()})

    def get_repo_abo(self, repo: GDO_GitRepo, user: GDO_User, channel: GDO_Channel):
        return self.get_channel_abo(repo, channel) if channel else self.get_user_abo(repo, user)

    def has_subscribed(self, repo: GDO_GitRepo, user: GDO_User, channel: GDO_Channel) -> bool:
        return True if self.get_repo_abo(repo, user, channel) else False

    def get_repo_abos(self, repo: GDO_GitRepo) -> list['GDO_GitAbo']:
        return self.table().select().where(f'gra_repo={repo.get_id()}').exec().fetch_all()

    async def announce(self, repo: GDO_GitRepo, update: GDT_RepoUpdate):
        commit = update._commit
        author = commit.author_name if hasattr(commit, 'author_name') else commit.author.name
        args = [update._added, repo.get_commit_url(getattr(commit, 'hash', None)), commit.message.strip(), author,
                update._files, update._insertions, update._deletions]
        for abo in self.get_repo_abos(repo):
            if chan := abo.get_channel():
                args[2] = Render.bold(commit.message.strip(), chan.get_server().get_connector().get_render_mode())
                await chan.send(self.render_update(chan.get_lang_iso(), args))
            elif user := abo.get_user():
                args[2] = Render.bold(commit.message.strip(), user.get_server().get_connector().get_render_mode())
                await user.send('msg_git_update', args)
            else:
                raise Exception("git abbo announce in not possible state.")

    @staticmethod
    def render_update(iso: str, args: list) -> str:
        """Translate an update, with a readable fallback during cache reloads."""
        text = tiso(iso, 'msg_git_update', args)
        if not text.startswith('msg_git_update'):
            return text
        return (f'{args[0]} Update(s) for {args[1]} - {args[2]} by {args[3]}. '
                f'{args[4]} file(s), +{args[5]}/-{args[6]} lines.')

    async def announce_pull_request(self, repo: GDO_GitRepo, pull: GDO_GitPullRequest):
        for abo in self.get_repo_abos(repo):
            args = (repo.render_name(), pull.gdo_val('gpr_number'), pull.gdo_val('gpr_url'),
                    pull.gdo_val('gpr_title'), pull.gdo_val('gpr_author'))
            if channel := abo.get_channel():
                await channel.send(tiso(channel.get_lang_iso(), 'msg_git_pr_opened', args))
            elif user := abo.get_user():
                await user.send('msg_git_pr_opened', args)

    async def announce_new_branches(self, repo: GDO_GitRepo, branches: tuple[str, ...]):
        summary = ', '.join(branches[:8])
        if len(branches) > 8:
            summary += f' (+{len(branches) - 8})'
        args = (repo.render_name(), summary)
        for abo in self.get_repo_abos(repo):
            if channel := abo.get_channel():
                await channel.send(tiso(channel.get_lang_iso(), 'msg_git_branches_added', args))
            elif user := abo.get_user():
                await user.send('msg_git_branches_added', args)
