---
name: drupalorg-release
description: "Prepare a drupal.org project release: get the changelog from drupal-mrn, write the release note prose and the short description, and put the full notes in the clipboard. Use when a release or tag is the next step, or when asked for release notes for a drupal.org project.\n"
---

# Preparing a drupal.org release

The user creates the tag in the GitLab UI. The per-issue list comes from [drupal-mrn](https://drupal-mrn.dev). They may tag first and then ask for the notes. Your job ends with the full release notes in their clipboard. Don't write `git tag` or `git push` commands, and don't write the per-issue list by hand.

Load `drupalorg-writing` for the HTML rules. If the user has a writing skill, load it for voice. Otherwise, write in plain, direct language.

## Step 1: Find the range

List the project's tags and branches:

```
GET https://api.drupal-mrn.dev/project?project=<project>
```

The `from` tag is the last release. The `to` value is the new tag, or the branch before it's tagged.

Before you say a release has to wait for another project, check whether it installs and passes CI with that project's current release. If only a newer Drupal version is blocked, it can ship now. Say so in the notes.

## Step 2: Get the changelog

```
GET https://api.drupal-mrn.dev/changelog?project=<project>&from=<from>&to=<to>&format=markdown
```

- Pass `from` when `to` is a branch. For a tag, the API finds the previous release itself.
- Use `format=json` when you need the changes grouped by type or the change records.
- A large release can take up to 28 seconds. Responses are cached for 24 hours.
- Errors come back as JSON with a `message` that says how to fix the request. If a call fails, read https://drupal-mrn.dev/llms.txt before you try another URL.

Fetch it yourself; the API is built for agents. If the output is wrong, such as a mangled issue title, report it at https://github.com/mglaman/drupal-mrn.

## Step 3: Write what the changelog can't show

The release node gets prose above the drupal-mrn output. Cover only what a site owner or client has to act on:

- Breaking changes, with what to change.
- Dependency constraint changes, such as a new minimum core or library version.
- Behavior changes that clients must adapt to, such as new error codes.
- New config keys that existing sites don't get without an update hook.

Base each item on the merged code or its MR diff, not on issue titles. This also applies when you list release note items before the tag. Read the diffs of the test modules' plugins too: they show what other modules have to change. MR descriptions don't feed the release notes, even when they carry a "Release note" paragraph.

Write the prose as HTML with `<h3>`, `<code>`, `<a>`, and `<table>` only. drupal.org turns blank lines into paragraphs, so don't add `<p>` tags.

Also write a one-line short description for the downloads section of the project page: the two or three headline changes, with no links.

## Step 4: Hand over the full notes

Build one HTML file: the prose first, then the drupal-mrn output from `format=html` without its "Add a summary here" line. Copy the file to the clipboard with `pbcopy` and check it with `pbpaste`. Off macOS, use the system's clipboard tool, such as `wl-copy` or `xclip`. If there isn't one, give the user the file path.

Give the user:

1. The tag name and the commit it goes on.
2. The short description.
3. The file path, and whether the full notes are in their clipboard.

Dropping support for an old Drupal core version is fine in a patch release or an RC. Composer keeps those sites on the last release they can install. See https://mglaman.dev/blog/drupal-module-semantic-versioning-drupal-core-support. Put the change in the release note prose, and don't flag it as a semver problem.

When a new project nears its first stable release, suggest tagging a release candidate first. A design that changes right after 1.0.0 costs a major version.
