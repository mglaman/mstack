---
name: drupalorg-writing
description: >
  Format text for drupal.org and git.drupalcode.org: issue comments, issue
  summaries, change records, release notes, and MR notes. Use whenever you
  draft something the user will post to a Drupal.org issue queue or GitLab
  work item or MR, alongside their writing skill if they have one.
---

# Writing for drupal.org

If the user has a writing skill, load it for voice. Otherwise, write in plain, direct language. This skill covers where the text goes and how it renders.

## Pick the format

- **GitLab work items and MRs take Markdown.**
- **Legacy issue queues take HTML.** Drupal core and any project whose issues are still on drupal.org use this. There's no write API, so draft each summary, comment, or change record as an HTML file in a temp directory (the scratchpad in Claude Code) for the user to paste. Copy one to the clipboard when asked, with `pbcopy < file.html` on macOS.

## Legacy issue queue HTML

- No `<p>` tags. Separate paragraphs with a blank line, including after `</pre>`.
- Use `<h3>` and `<h4>` for headings. In issue summaries, keep the template's ids, like `<h3 id="summary-problem-motivation">`.
- Use `<code>` inline, `<ul><li>` or `<ol><li>` for lists, and `<a>` for links.
- Write code blocks like this, with `->` and `=>` written literally. An escaped `&gt;` renders double escaped in issue summaries and comments:

```html
<pre class="codeblock"><code class="language-php">$value = $item->getValue();
</code></pre>
```

Change records are the exception: escape `>` as `&gt;` inside `<pre>` and `<code>`.

## Content

- Link legacy issues as `https://www.drupal.org/i/<nid>`. That short form doesn't work for GitLab work items. Link them as `https://git.drupalcode.org/project/<name>/-/work_items/<iid>`.
- Link MRs as `https://git.drupalcode.org/project/<name>/-/merge_requests/<iid>`.
- Name a branch's base by branch and commit ("based on 8.x-1.x at `346d626`"), not by an MR that merged into it ("on top of !30").
- When you also posted MR notes, the issue comment points to them, like "I left notes on the MR for the feedback in #10." Don't repeat them.
- Don't commit the user to work they didn't take on. Cut "I'll open an issue for…" and similar promises unless they said them. Leave the owner of an open item unstated.
- When a note names a reviewer the user requested, write "I asked <user> to review it." Requesting a review doesn't mean they agreed or started.
- When a decision came from a conversation elsewhere, say where it happened without naming who agreed: "We talked this through in Slack." Tell the user who you left out, so they can add the name.
- Don't name internal tracker IDs, such as company Jira tickets or internal spec items, in public comments. State the ask in public terms, like "write the contract in the work item."
- In commit messages, keep `By:` lines exactly as the user pastes them. drupal.org builds them for credit, and a drupal.org username can contain spaces and differ from the GitLab one. Edit only the subject and body.
- Keep review comments short. A review that finds nothing left to fix is a line or two: the feedback is addressed, plus anything a committer must know. Leave out the list of checks you ran. Saying it looks correct already says you checked. The long verification goes in your reply to the user.
- Leave out "Tested on <sha>: FooTest passes" lines. CI already reports that. Mention a test run only when it shows something CI doesn't, such as a probe that reproduces a bug.
- To change the schedule on someone else's work item, write a suggestion to its author ("Could this move to rc2?"), never "Changing the plan:". Check who the author is first.
- Projects can have several maintainers. Don't write as if the user alone merges, like "before I merge". Write "before merge".
- A change record covers only what the change makes different. Leave out behavior that worked the same way before. When two notes touch the same API at different levels, such as a field and a field type's property, name the level in each.
