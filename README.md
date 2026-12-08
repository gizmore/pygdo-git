# pygdo-git

Generic Git watcher for PyGDO. It invokes the local `git` client, so it can
monitor GitHub, GitLab, Gitea, self-hosted repositories, and plain SSH/HTTPS
remotes without a platform API or an access token.

```text
$git.add pygdo https://github.com/gizmore/pygdo.git
$git.abbo pygdo       Subscribe this channel (or your private chat).
$git.abbo pygdo 0     Unsubscribe it again.
$git.log pygdo        Show the tracked remote default branch's commit history.
```

`git.add` checks a remote out below `files/git_repo/<shortname>/` and records its
current remote branches without announcing old activity. The timer fetches all
origin branches without merging, rebasing or changing the working tree. It
reports new branches separately and counts new commits only once even if they
appear on multiple branches. A rewritten branch gets a fresh baseline rather
than a replay. Existing tracked repositories establish a quiet branch
baseline on their first poll after upgrading.

Apply the Git module schema update before restarting Dog: it adds the stored
remote-branch snapshot and a separate last-attempt timestamp for PR polling.
A browser link is derived for common HTTP and SSH forge URLs; bare Git
repositories keep working but naturally have no web commit page.

The optional provider parameter is `generic`, `github`, `gitlab`, `gitea`, or
`bitbucket`. `generic` auto-detects GitHub, GitLab, Gitea/Forgejo/Codeberg and
Bitbucket for familiar hostnames. The provider only controls browser
commit/compare links; cloning remains ordinary Git.

## Pull requests

GitHub repositories are also checked for newly opened public pull requests.
The first API scan establishes a quiet baseline, so enabling the watcher never
replays the repository's existing PR list. Later PRs are announced to the same
`git.abbo` subscriptions as commits. The GitHub endpoint is public and needs
no token for normal public-repository polling; if it is unavailable, commit
watching continues normally.
