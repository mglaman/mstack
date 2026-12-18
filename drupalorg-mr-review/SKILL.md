---
name: drupalorg-mr-review
description: >
  Review a Drupal.org GitLab MR and post review comments as pending drafts
  using glab. Use when asked to review a merge request, check MR changes, or
  leave inline feedback on specific lines of a Drupal.org MR.
---

# /drupalorg-mr-review

**Purpose:** Review a Drupal.org GitLab MR and post the findings as pending draft comments. The user reads them on GitLab and clicks "Submit review" to publish.

**Usage:** `/drupalorg-mr-review <ref>` or `/drupalorg-mr-review <ref> <mr-iid>`

`<ref>` is the issue the MR belongs to:

- **GitLab work item**, which most contrib projects use: `'<project>#<iid>'`, quoted for zsh. Don't pass the bare ID.
- **Legacy drupal.org issue**, such as Drupal core: the bare nid.

---

## Instructions

### Step 1: Gather context

`cd` to the module directory so `glab` resolves `:id` to the right GitLab project.

```bash
drupalorg issue:show <ref> --with-comments --format=llm
drupalorg mr:list <ref> --format=llm
```

If `<mr-iid>` was not supplied and there are several MRs, ask the user which to review.

```bash
drupalorg mr:files <ref> <mr-iid>
drupalorg mr:diff <ref> <mr-iid>
glab api --paginate "projects/:id/merge_requests/<mr-iid>/discussions?per_page=100"
```

Read the existing discussions so you don't repeat feedback that's already there.

Load `drupalorg-workflow` for issue forks, labels, and CI.

---

### Step 2: Review the changes

Check out the MR branch in the module checkout, so the user can read the code in their editor. First run `git status --short` and note the current branch. Step 6 switches back to it. If the checkout has uncommitted changes, ask before switching. Use a scratch copy only for probes, such as mutation tests, that must not touch the checkout.

```bash
drupalorg issue:setup-remote <ref>
drupalorg issue:checkout <ref> <branch>
```

Work through each changed file. For each finding, note:
- File path
- Line number in the **file**, counting from line 1. Not the line within the diff hunk.
- Whether it must change before merge, and where: this MR or a new issue

Only state what you ran or read. Before you claim "other tests do X", grep for it. Before you doubt a failure the author reports, reproduce it. Run any code you suggest, test snippets included, exactly as written.

For each piece the MR adds, such as a service, stored state, a lock, or a subscriber, name the case it covers. Remove it locally and run the tests: the tests that fail show what it does. If that case looks unnecessary, find where the requirement came from (the work item, its parent issue, or a product spec) before asking to remove it.

If the user has an engineering skill, load it before you review. Load `drupalorg-writing` before drafting any comment, and the user's writing skill if they have one. Otherwise, write in plain, direct language. Check every draft, including redrafts after feedback, against those skills.

Open each comment with the action you want, and say whether it belongs in this MR or a new issue.

**[PAUSE]** Present your findings to the user before posting. Confirm which comments to post and whether any should be reworded.

---

### Step 3: Post draft comments

Use the helper script at `${CLAUDE_SKILL_DIR}/mr-comment.py`. Claude Code fills in `${CLAUDE_SKILL_DIR}`. In other agents, replace it with the directory that holds this SKILL.md. Drafts are visible only to the user until they submit the review.

Run it from the module directory, or pass `-R project/<name>` first to run it from anywhere:

```bash
python3 ${CLAUDE_SKILL_DIR}/mr-comment.py -R project/drupal draft-list 17620
```

**Inline draft:**

```bash
python3 ${CLAUDE_SKILL_DIR}/mr-comment.py draft-inline \
  <mr-iid> path/to/file.php 42 "Your comment text."
```

The script fetches the diff refs and finds the line in the MR diff. It sets `old_line` for unchanged lines inside a hunk. A line outside every hunk can't be anchored, so the script refuses it and lists the lines you can use. Pick the nearest one. The line number is always in the new file, so to comment on removed code, anchor on the nearest line that replaced it.

`OK draft_id=... file=... line=...` confirms the draft is anchored.

**General draft:** put every finding that has no line in one numbered note:

```bash
python3 ${CLAUDE_SKILL_DIR}/mr-comment.py draft-note <mr-iid> - <<'EOF'
1. Rename ... in this MR.
2. Open a new issue for ...
EOF
```

A body of `-` reads from stdin. Use a quoted heredoc for multi-line Markdown.

**Manage drafts:**

```bash
python3 ${CLAUDE_SKILL_DIR}/mr-comment.py draft-list <mr-iid>
python3 ${CLAUDE_SKILL_DIR}/mr-comment.py draft-edit <mr-iid> <draft_id> "New text."
python3 ${CLAUDE_SKILL_DIR}/mr-comment.py draft-delete <mr-iid> <draft_id>
```

`draft-edit` replaces an inline draft with a new one, so it gets a new ID. GitLab drops the position when you change only the text.

Don't publish the drafts yourself. Run `draft-publish <mr-iid>` only when the user asks.

---

### Step 4: Live comments

Use these only when the user asks for a live comment instead of a draft:

```bash
# Inline. Get the SHAs from the MR's diff_refs.
python3 ${CLAUDE_SKILL_DIR}/mr-comment.py inline \
  <mr-iid> <base_sha> <start_sha> <head_sha> path/to/file.php 42 "Text."

python3 ${CLAUDE_SKILL_DIR}/mr-comment.py note <mr-iid> "Text."

# Reply to a thread.
python3 ${CLAUDE_SKILL_DIR}/mr-comment.py find-discussion <mr-iid> <note_id>
python3 ${CLAUDE_SKILL_DIR}/mr-comment.py reply <mr-iid> <discussion_id> "Text."

python3 ${CLAUDE_SKILL_DIR}/mr-comment.py list <mr-iid> [limit]
python3 ${CLAUDE_SKILL_DIR}/mr-comment.py delete <mr-iid> <note_id>
```

---

### Step 5: Set the verdict label (GitLab work items only)

Do this after the user submits the review. Skip it for projects whose issue queue is still on Drupal.org, such as Drupal core; the bot only listens on GitLab work items.

```bash
drupalorg issue:label <ref> state::rtbc
drupalorg issue:label <ref> state::needsWork
```

Never put `/do:label` or other quick actions in an MR note. They only work in work item comments.

If you asked for any change, including a doc or skill the MR makes stale, the verdict is needs work, not RTBC. A confirmed defect blocks the merge even when it predates the MR, unless a work item already tracks it.

---

### Step 6: Restore the checkout

After the user submits the review, and after Step 5 sets the verdict label where it applies, switch the module checkout back to the branch you noted in Step 2. Run `git status --short` first. If the checkout has changes, leave it on the MR branch and tell the user why. Keep the local MR branch so the user can come back to it.

---

## Notes

- `glab api` writes that use `--input` need `-H "Content-Type: application/json"`, or GitLab returns HTTP 415. The script sends it.
- `glab api -f "position[new_line]=10"` does not nest into JSON. The comment posts unanchored. Send a JSON body, as the script does.
- Without `-R`, run the script inside a git checkout. From any other directory, glab fails with "Unable to expand placeholder in path".
- Don't comment on commit messages when the project squash-merges.
