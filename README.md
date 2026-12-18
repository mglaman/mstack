# mstack

The agent skills I use to work on Drupal core, contrib modules, and Drupal.org issues. I'm [Matt Glaman](https://mglaman.dev), and these are the commands, gotchas, and review habits I kept having to explain to my coding agent.

They work with Claude Code, GitHub Copilot, OpenCode, and other agents that load skills.

## Skills

- `drupal-engineer`: Drupal rules and gotchas for code, tests, and older core support.
- `drupal-core-mr`: work on Drupal core issues and MRs.
- `drupalorg-workflow`: issue forks, MRs, labels, triage, and CI on git.drupalcode.org for contrib projects.
- `drupalorg-mr-review`: review a Drupal.org GitLab MR and post the findings as draft comments.
- `drupalorg-writing`: format issue comments, summaries, change records, and MR notes for drupal.org.
- `drupalorg-release`: get the changelog from [drupal-mrn](https://drupal-mrn.dev) and write the release notes.

The skills tell the agent never to merge an MR, and to leave review comments as drafts. You read them and click "Submit review".

## Requirements

- [`drupalorg`](https://github.com/mglaman/drupalorg-cli), the Drupal.org CLI
- [`glab`](https://gitlab.com/gitlab-org/cli), logged in with `glab auth login --hostname git.drupalcode.org`
- `jq` and Python 3

## Install

### Claude Code

```
/plugin marketplace add mglaman/mstack
/plugin install mstack@mstack
```

Plugin skills are namespaced, for example `/mstack:drupalorg-mr-review`.

### Other agents

Install with [`npx skills`](https://github.com/vercel-labs/skills):

```
npx skills add mglaman/mstack -g -a github-copilot opencode
```

Update with `npx skills update -g`.

## Bring your own writing and engineering skills

These skills cover Drupal and Drupal.org. They don't cover how you write or how you approach code. I keep my own writing and engineering skills private, because yours should sound like you.

Create two skills of your own:

- **A writing skill:** your tone, the phrases you avoid, and how you ask for changes in a review.
- **An engineering skill:** how you scope work, what you look for in a review, and how you write commits and PRs.

Then tell your agent to always use them in your global instructions file. For Claude Code, that's `~/.claude/CLAUDE.md`. For other agents, it's usually a global `AGENTS.md`; check your agent's docs for the path.

```markdown
Always use my-writing-skill when writing comments, replies, or code comments.
Always use my-engineering-skill when writing or reviewing code.
```

mstack looks for both. Its skills say "if the user has a writing skill, load it", and your global instructions tell the agent which one that is. Without them, the skills still work, and the agent writes in plain, direct language.

## License

[MIT](LICENSE)
