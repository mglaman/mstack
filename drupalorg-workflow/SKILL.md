---
name: drupalorg-workflow
description: >
  Work on a Drupal.org contrib project through git.drupalcode.org: read work
  items, push to issue forks, open MRs, set state labels, triage, and check
  CI pipelines. Use for any task that touches a contrib issue, work item, MR,
  or pipeline, in any workspace. drupal-core-mr covers Drupal core.
---

# Drupal.org contrib workflow

Get the user's git.drupalcode.org username before you write or check anything as them:

```bash
glab api user --hostname git.drupalcode.org | jq -r .username
```

Write notes in the first person as the user. Their earlier notes show up under that username, so a re-review says "my earlier notes", not "<username>'s notes".

Use the `drupalorg` CLI first, and `glab` for what it can't do. Run both from the module checkout so `glab` resolves `:id` to the right project. Pass `--format=llm` to read commands.

Load `drupalorg-writing` before drafting anything you'll post, and `drupalorg-mr-review` to review an MR.

## Legacy issue or work item

Check which one a project uses before you link, draft, or label anything:

- **GitLab work item:** `https://git.drupalcode.org/project/<project>/-/work_items/<iid>`. Refer to it as `'<project>#<iid>'`, quoted for zsh. It takes Markdown and `state::` labels.
- **Legacy issue:** `https://www.drupal.org/node/<nid>` or `https://www.drupal.org/i/<nid>`. It takes HTML and has no write API, so draft text for the user to paste.

Never link a work item as `drupal.org/i/<iid>`. Work item IDs share the node number sequence and point to unrelated nodes. Work item IDs aren't unique across projects either, so always pair the ID with its project.

```bash
drupalorg issue:show '<project>#<iid>' --with-comments --format=llm
drupalorg mr:list '<project>#<iid>' --format=llm
drupalorg mr:diff '<project>#<iid>' <mr-iid>
drupalorg mr:status '<project>#<iid>' <mr-iid> --format=llm --no-cache
drupalorg mr:logs '<project>#<iid>' <mr-iid>
```

- A bare work item ID defaults to `project/drupal` and 404s or finds nothing. Pass `'<project>#<iid>'`. A legacy issue nid works bare.
- Don't pass a work item URL to `mr:list`. It lists every open MR in the project.
- Check the project's default branch before you assume `1.x`. Many use `1.0.x` or `2.x`.

## Push to an issue fork

Push over SSH to the issue fork, not to `origin`:

```bash
drupalorg issue:fork '<project>#<iid>'
drupalorg issue:get-access '<project>#<iid>'
drupalorg issue:setup-remote '<project>#<iid>'
glab api "projects/issue%2F<project>-<iid>/members/all" | grep <username>
```

- The SSH host is `git.drupal.org`. Port 22 on `git.drupalcode.org` times out.
- A fork can come up with only the issue author as a member, even when the user posted `/do:fork`. Run `issue:get-access` and confirm the membership before you push.
- Legacy issues have no work item, so `issue:get-access` can't work. Ask the user to click "Get push access" on the issue page.
- The fork number can differ from the work item number. Take it from the MR: `source_project_id`, then `glab api projects/<id>` for `ssh_url_to_repo`.
- If `issue:setup-remote` builds a broken remote name such as `-<iid>`, add it by hand: `git remote add <project>-<iid> git@git.drupal.org:issue/<project>-<iid>.git`.
- drupalbot creates `<iid>-issue-branch` on a new fork from the current default branch. Fetch it and rebase onto it before the first push, or the push is rejected.
- If SSH is blocked in a sandbox, push through the Commits API: `POST projects/<fork-id>/repository/commits` with an `actions` array. It makes a new SHA, so check the branch afterward.

### Commits and history

- Fix merge conflicts by rebasing onto the target branch. Don't merge the target branch in. You don't need to ask first, and the push is part of the rebase: push right away, also to another contributor's issue fork (run `issue:get-access` first). Let CI run the tests. Ask only when a conflict needs a judgment call about someone else's code.
- Use `--force-with-lease` only on the push right after a rebase. Later commits are fast-forwards and take a plain `git push`.
- Keep every contributor commit and its author. drupal.org credit comes from that history. Never squash or fixup other people's commits, and never amend. Put your fixes in a new commit.
- Match the project's commit style. Check `git log --oneline -5` on the default branch first.
- macOS paths are case-insensitive and git paths are not, so `git add` with the wrong case stages nothing. Copy paths from `git ls-files` and run `git status --short` before each commit.

### Open an MR

```bash
glab mr create -R project/<project> --head issue/<project>-<iid> \
  --source-branch <branch> --target-branch <default-branch> --title '<title>'
git remote remove glab-head
```

- Without `--head`, the source is the parent project and the MR comes up empty.
- `glab mr create --head` leaves a `glab-head` remote behind. Remove it before the next `mr create`.
- Match the MR title to the project's squash commit format, not GitLab's default `Resolve #<iid> "…"`.
- An `Issue #N:` title doesn't close work item N. Put `Closes #<iid>` in the description, and check `glab api "projects/:id/merge_requests/<iid>/closes_issues"` lists the MR's own work item.
- If the project has `.gitlab/merge_request_templates/Default.md`, fill it in.
- If the MR raises a minimum version, say why in the MR description and the work item.
- Array fields such as `reviewer_ids` silently do nothing with `-f`. Send them in a JSON body with `--input` and `-H "Content-Type: application/json"`. Any `glab api --input` write without that header gets HTTP 415.

## Merging

Never merge an MR, set auto-merge, or offer to. The user sets auto-merge with the formatted, attributed commit message. Say it's ready and list the MRs in merge order. Never push to a project's default branch unless the user says yes in that moment.

- `glab mr approve` returns 403 on public projects; approvals are off. Give a +1 with an MR note instead. Private `security/` forks do take approvals, and the user clicks Approve themselves.
- Before you say a second MR will need a rebase, check `merge_trains_enabled` on the project. With merge trains on, several MRs auto-merge in order without a rebase only if they don't change the same lines. Compare their changed files first, and list any MR that overlaps one ahead of it as needing a rebase after that one merges.
- Before you call an MR ready to merge, check that someone other than its author reviewed it: RTBC on the work item, or a +1 note on the MR. A green pipeline after a rebase only means it can merge, not that it's been reviewed.
- When you watch an MR on auto-merge, stop and report when it merges, when `merge_when_pipeline_succeeds` turns false, or when its pipeline fails. An MR that drops out of a merge train stays open with auto-merge off, so a loop that waits for `merged` never ends.
- The user may not be able to merge every project they review. Before you list an MR as theirs to merge, check that they can merge it there. If you can't tell, ask.

## Labels and state

```bash
drupalorg issue:label '<project>#<iid>' state::needsReview
drupalorg issue:unlabel '<project>#<iid>' <label>
```

- Pass one label per argument. Quoting several labels as one string creates one bogus label. Remove it with `issue:unlabel`.
- Never use `drupalorg issue:relabel`. It replaces every label on the work item. `state::` labels are scoped, so adding a new one already replaces the old one.
- Read the current labels before you change them, so you can restore them.
- `glab issue update --label` returns 403, and `glab issue create -l` reports success without applying the label. Create the work item, then label it with `drupalorg issue:label`.
- drupalbot applies labels and `/do:` commands asynchronously, sometimes after minutes. Post once and move on. Don't retry or fall back to the API.
- `/do:label` and other quick actions only work in work item comments. They do nothing in an MR note.
- Comment on a work item with `glab issue note <iid> -R project/<project> -m "…"`.

### Work item Status

The Status widget doesn't follow `state::` labels. Only closing sets it to Done. During triage, set an open work item with an MR to In progress. First check whether drupalbot now syncs Status with labels. Use GraphQL through curl:

```bash
curl -s https://git.drupalcode.org/api/graphql \
  -H "Authorization: Bearer $(glab config get token --host git.drupalcode.org)" \
  -H "Content-Type: application/json" \
  -d '{"query":"mutation { workItemUpdate(input: {id: \"gid://gitlab/WorkItem/<global-id>\", statusWidget: {status: \"gid://gitlab/WorkItems::Statuses::SystemDefined::Status/2\"}}) { errors workItem { widgets { ... on WorkItemWidgetStatus { status { name } } } } } }"}'
```

Status IDs: 1 To do, 2 In progress, 3 Done, 4 Won't do, 5 Duplicate. Get the global ID from `project.workItems(iids:)`. Read the returned status: on a project where the user lacks rights, it returns `errors: []` and changes nothing.

`glab api graphql` runs logged out on git.drupalcode.org, so it ignores user-scoped filters such as `subscribed`. Use curl with the Bearer token for GraphQL. REST calls through `glab api` authenticate fine.

## Triage

- Before you file a work item, search the project's open work items and read the comments of the top hits, not only the titles.
- Before a note cites a work item, check that it's still open. If it closed as a duplicate, link the live one.
- To close a duplicate: post a note, add `state::closed` and `why::duplicate` with `issue:label`, link the live work item, then `glab issue close <iid> -R project/<project>`.
- Before you close something as already fixed, run `git tag --contains <sha>` and name the release in the note.
- Project Update Bot MRs say "Relates to", so merging one doesn't close its work item. After the merge, label it `state::fixed` and close it.
- Record dependencies with the issue links API. It needs the numeric project ID, and you must be a member of both projects. Otherwise, state the relation in a note on each side.

```bash
PID=$(glab api "projects/project%2F<project>" | jq .id)
glab api -X POST "projects/$PID/issues/<iid>/links" \
  -f target_project_id=$PID -f target_issue_iid=<iid2> -f link_type=is_blocked_by
```

- If a create, note, push, or label command is interrupted or rejected, check whether it ran before you retry. The request may have gone out anyway.

## CI pipelines

- MR pipelines run on the fork project, not the parent. Read the MR's `head_pipeline` for the right `id` and `project_id`.
- Merge-result pipelines run on the merge commit, so `pipelines?sha=<branch-sha>` never matches them.
- Pass `--no-cache` to `mr:status` when polling, or you read the old pipeline. To wait for a new pipeline, compare pipeline IDs, not `created_at`.
- `mr:logs` also prints jobs that are allowed to fail. Trust `mr:status` for pass or fail.
- Check a red job's `allow_failure` before you call it a blocker. `next minor` and `previous major` jobs often allow failure and fail on the default branch too. Some projects gate tests behind lint, so a red lint job there blocks.
- After a push, `detailed_merge_status` can show a stale `conflict` for several minutes. Test-merge locally before you call it a real conflict.
- The API can't create a pipeline on git.drupalcode.org (404). Ask the user to use the "Run pipeline" page, which takes `var[NAME]=value` query args.
- Before you turn on a new CI job, check how a sibling module set it up. Next-major jobs usually need a `.deprecation-ignore.txt` and `DRUPAL_DEPRECATION_FILTER_CONFIG`.
- `glab api` output can hold raw control characters that break `jq`. Parse it with `python3 -c 'import json,sys; d=json.loads(sys.stdin.read(), strict=False)'`.

## Test an MR locally

Check out the MR branch in the workspace's module checkout and run the tests there. Run `git status --short` first, tell the user which branch the checkout was on, and ask before switching only if it has uncommitted changes. Check the workspace's `AGENTS.md` for test commands before you say a module's tests can only run in CI.

Run the test classes closest to the change, plus PHPCS and PHPStan on the touched files. CI runs the full suite. Before you doubt a failure an author reports, reproduce it. Load `drupal-engineer` for test harnesses, scratch sites, and update paths.
