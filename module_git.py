import os
from git import GitCommandError

from gdo.base.Application import Application
from gdo.base.GDO_Module import GDO_Module
from gdo.base.GDT import GDT
from gdo.base.GDO import GDO
from gdo.base.Logger import Logger
from gdo.date.GDT_Duration import GDT_Duration
from gdo.date.Time import Time
from gdo.git.GDO_GitAbo import GDO_GitAbo
from gdo.git.GDO_GitRepo import GDO_GitRepo
from gdo.git.GDO_GitPullRequest import GDO_GitPullRequest
from gdo.ui.GDT_Link import GDT_Link


class module_git(GDO_Module):

    ##########
    # Config #
    ##########

    def gdo_module_config(self) -> list[GDT]:
        return [
            GDT_Duration('git_check_sleep').not_null().min(30).max(Time.ONE_WEEK).initial('1m'),
        ]

    def cfg_sleep(self) -> float:
        return self.get_config_value('git_check_sleep')

    ##########
    # Module #
    ##########
    def gdo_classes(self) -> list[type[GDO]]:
        return [
            GDO_GitRepo,
            GDO_GitAbo,
            GDO_GitPullRequest,
        ]

    def gdo_init_sidebar(self, page):
        user = Application.get_current_user()
        if user and user.is_authenticated():
            page._left_bar.add_field(GDT_Link('git_code').href(self.href('git_repos')).text('link_git_code'))

    ##########
    # Events #
    ##########

    def gdo_subscribe_events(self):
        Application.EVENTS.add_timer(self.cfg_sleep(), self.git_timer)

    @staticmethod
    def is_running_dog_process() -> bool:
        """CLI/REPL can set IS_DOG too; require this process to own the Dog PID."""
        if not Application.IS_DOG or Application.IS_HTTP or getattr(Application, 'IS_REPL', False):
            return False
        from gdo.core.method.launch import launch
        try:
            with open(launch.lock_path(), encoding='ascii') as lock:
                return int(lock.read().strip()) == os.getpid()
        except (OSError, ValueError):
            return False

    async def git_timer(self):
        sleep = self.cfg_sleep()
        try:
            if not self.is_running_dog_process():
                return
            cut = Time.get_date(Application.TIME - sleep)
            if repo := GDO_GitRepo.table().select().where(f"repo_ready IS NOT NULL AND repo_checked < '{cut}'").order('repo_checked').first().exec().fetch_object():
                try:
                    update = await repo.check_repo()
                except (GitCommandError, OSError, ValueError) as error:
                    Logger.warning(f'Cannot fetch Git activity for {repo.render_name()}: {type(error).__name__}')
                else:
                    if update.commits:
                        await GDO_GitAbo.table().announce(repo, update.commits)
                    if update.new_branches:
                        await GDO_GitAbo.table().announce_new_branches(repo, update.new_branches)
                for pull in await repo.check_pull_requests_async():
                    await GDO_GitAbo.table().announce_pull_request(repo, pull)

        finally:
            Application.EVENTS.add_timer(sleep, self.git_timer)
