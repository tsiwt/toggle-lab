# skills/

`flagsmith-ship-and-prove/` is this project's Track 04 submission: a
portable [Agent Skill](https://agentskills.io/specification) (the open
`SKILL.md` format used by Claude Code, GitHub Copilot, Codex, and others).

To use it with a coding agent, copy (or symlink) the folder into wherever
that agent looks for skills, e.g.:

```bash
# Claude Code / Claude.ai — project-level
cp -r flagsmith-ship-and-prove /path/to/your/project/.claude/skills/

# GitHub Copilot CLI — project-level
cp -r flagsmith-ship-and-prove /path/to/your/project/.github/skills/
```

Then ask the agent to use it, e.g. "set up a Flagsmith experiment for the
signup form test using the flagsmith-ship-and-prove skill." See
`flagsmith-ship-and-prove/SKILL.md` for what it does and in what order.
