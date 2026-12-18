# Agent instructions

Each top-level directory with a `SKILL.md` is one skill. The skills ship two ways: as a Claude Code plugin through `.claude-plugin/`, and through `npx skills` for GitHub Copilot, OpenCode, and other agents. Every skill has to work in all of them.

## Editing skills

- Refer to another skill in this repo by its plain name, like `drupalorg-writing`. The `mstack:` prefix exists only in the Claude Code plugin.
- Never name a personal writing or engineering skill. Write "If the user has a writing skill, load it" and say what to do when they don't.
- Write "the user", not a person's name or username.
- When a skill uses `${CLAUDE_SKILL_DIR}`, keep the line telling other agents to replace it with the directory that holds the SKILL.md.
- Give every Claude Code-only step a fallback for other agents.
- A new skill's `name` must match its directory name. Add it to the Skills list in `README.md`.
