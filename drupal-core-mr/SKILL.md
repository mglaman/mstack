---
name: drupal-core-mr
description: >
  Work on a Drupal core issue or merge request in a Drupal core git checkout:
  read the drupal.org issue, check out or push an MR branch, run core tests,
  draft review notes on git.drupalcode.org, and draft issue summaries or
  comments as HTML to paste on drupal.org. Use for any task that names a core
  issue (nid) or a project/drupal MR (!iid).
---

# Drupal core issues and MRs

Core issues live on drupal.org, not GitLab work items. Merge requests live on git.drupalcode.org in `project/drupal` (project ID 59858), targeting `main`. Each issue has a fork at `issue/drupal-<nid>`.

Load `drupal-engineer` for Drupal code and tests.

Run everything from the root of a Drupal core git checkout: the directory with `core/`, `vendor/`, and `.ht.router.php`.

## Read the issue and MR

```bash
drupalorg issue:show <nid> --with-comments --format=llm
drupalorg mr:list <nid> --format=llm
drupalorg mr:files <nid> <mr-iid> --format=llm
drupalorg mr:diff <nid> <mr-iid>
drupalorg mr:status <nid> <mr-iid> --format=llm --no-cache
glab api --paginate "projects/:id/merge_requests/<mr-iid>/discussions?per_page=100"
```

Pass the bare issue nid; core has no work item refs.

## Check out an MR to read or test it

```bash
git fetch -q origin merge-requests/<mr-iid>/head:mr-<mr-iid>
git switch mr-<mr-iid>
git diff $(git merge-base HEAD origin/main) HEAD
```

To test an older commit without leaving your branch, use a worktree that shares `vendor`:

```bash
git worktree add -q --detach <tmp>/mr<mr-iid> <sha>
ln -s "$PWD/vendor" <tmp>/mr<mr-iid>/vendor
```

When you finish, put the checkout back the way it was: switch to `main`, delete the `mr-*` branches and any scratch tests, `rm -f db.sqlite`, and remove worktrees with `git worktree remove` and `git worktree prune`. Check with `git status --short`.

## Push to an issue fork

Push to the issue fork, not `origin`. Add the fork's SSH remote, which is named `drupal-<nid>`:

```bash
drupalorg issue:setup-remote <nid>
git push --force-with-lease drupal-<nid> <branch>
```

- If the push is refused, ask the user to click "Get push access" on the drupal.org issue. Core issues have no work item, so `drupalorg issue:get-access` doesn't work.
- Fix conflicts by rebasing onto `origin/main` and force-pushing. Don't merge `main` in.
- Keep every contributor commit and its author. Never squash or fixup other people's commits. Put your fixes in a new commit, and never amend.
- `glab mr create --head issue/drupal-<nid>` leaves a `glab-head` remote behind. Remove it with `git remote remove glab-head` before you create another MR.
- Never merge. Core committers merge.

Commit messages follow `core/AGENTS.md` §5: plain text, short sentences, and no AI credit trailers.

## Run tests

These steps assume `core/phpunit.xml` (copied from `core/phpunit.xml.dist`) sets:

```xml
<env name="SIMPLETEST_BASE_URL" value="http://127.0.0.1:8080"/>
<env name="SIMPLETEST_DB" value="sqlite://localhost/db.sqlite"/>
```

```bash
vendor/bin/phpunit -c core <path-to-test-file-or-dir>
```

Functional tests need a web server. Start it in the background, check it, and stop it when you're done:

```bash
php -S 127.0.0.1:8080 .ht.router.php
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/core/install.php   # 200
```

- Run only the test classes closest to the change. CI runs the full suite.
- Every run leaves `db.sqlite` in the repo root. Delete it afterward.
- To prove a review claim, write a scratch kernel test next to the module's tests, for example `ReviewMr<iid>ScratchTest.php`. Show it fails without the fix and passes with it, then delete it.

## Code quality

```bash
vendor/bin/phpcs --standard=core/phpcs.xml.dist <files>
php -d memory_limit=-1 vendor/bin/phpstan analyze -c core/phpstan.neon.dist --no-progress <files>
core/scripts/dev/commit-code-check.sh --branch main
```

`commit-code-check.sh` also runs cspell, ESLint, and Stylelint. Run it before you push a change.

## Review an MR

Use `mr-comment.py` from the `drupalorg-mr-review` skill with `-R project/drupal`. Both skills install side by side, so the script sits next to this skill. Claude Code fills in `${CLAUDE_SKILL_DIR}`. In other agents, replace it with the directory that holds this SKILL.md. Show the user your findings and confirm which to post. Then post them as pending drafts, which the user reads and publishes.

```bash
M=${CLAUDE_SKILL_DIR}/../drupalorg-mr-review/mr-comment.py
python3 $M -R project/drupal draft-inline <mr-iid> core/path/File.php 42 - <<'EOF'
...
EOF
python3 $M -R project/drupal draft-note <mr-iid> - <<'EOF'
1. Rename ... in this MR.
2. Open a new issue for ...
EOF
python3 $M -R project/drupal draft-list <mr-iid>
```

- Put all feedback that has no line in one numbered general note. Inline notes stay separate.
- Open with the first action, not a count like "Two things left to do:". Each item says where the work happens: this MR or a new issue. Don't write "non-blocking" or "follow-up" alone. Send gaps that nothing in core hits to a new issue.
- Only state what you ran or read. Grep before "as other tests do". Don't ask for defensive changes unless you showed a failure.
- Run any code you suggest exactly as written before you post it.
- Don't comment on commit messages. Core squash-merges.
- There's no label step. Issue status changes happen on drupal.org.
- If the issue has a change record, check it against the code before you draft the issue comment. Don't ask the contributor to fix its gaps. Give the user the exact replacement text and where it goes, so they can edit the change record. When the MR is otherwise RTBC, also draft any follow-up issue for them to open.

## Write for drupal.org

Load `drupalorg-writing` for the HTML format, links, and change records. Core issues use the legacy queue, so everything you draft for drupal.org is an HTML file to paste.

- If the user has a writing skill, load it and write in their voice. Otherwise, write in plain, direct language. Don't apply the word limits and style rules in `core/AGENTS.md` §2.
- End every comment, MR note, and summary edit with this line, as `core/AGENTS.md` §1 requires:

      Generated with the help of an LLM.
