# claude-agent-team

A multi-role agent team for Claude Code: **planner → coder → workers → reviewer**.
You only talk to the planner. It writes `PLAN.md`, hands each round to the coder (who splits the work across
easy/medium/hard workers by difficulty), then the reviewer checks the result and writes `REVIEW.md`.
Token/time logging and a live tmux dashboard are included.

| Role | Model | Job |
|---|---|---|
| planner | sonnet | Clarifies requirements, writes `PLAN.md`, drives the loop (never edits code) |
| coder | sonnet | Delegates tasks to workers, verifies, writes `HANDOFF.md` |
| worker-easy / medium / hard | haiku / sonnet / sonnet | Each does exactly one task |
| reviewer | sonnet | Reviews against `HANDOFF.md`, writes `REVIEW.md` (never edits code) |
| review-runner / review-worker | haiku / sonnet | Runs tests compactly / reviews one code area |

## Quick install (new machine)

```bash
git clone https://github.com/trgianghuynh1808/claude-agent-team.git
cd claude-agent-team
./install.sh --check             # verify required tools
./install.sh /path/to/project    # install into a project
cd /path/to/project && .claude/team.sh
```

Full walkthrough from a blank machine (installing Claude Code, logging in, gh, tmux, ...): **[docs/SETUP.md](docs/SETUP.md)**.

## Layout

```
install.sh                  installs into a project (merges settings.json, keeps existing config)
template/.claude/
  agents/*.md               the 8 agent definitions
  hooks/log.py              event/token logging (SubagentStart/Stop, PostToolUse hooks)
  hooks/runtests.py         compact test runner, cached by code state
  hooks/follow-agents.py    live view inside subagents
  hooks/show-plan.py        progress board from PLAN/HANDOFF/REVIEW
  hooks/analyze.py          log summary for tuning model allocation
  settings.json             sets default agent = planner and registers hooks
  team.sh                   opens tmux: planner | live subagents | plan board
docs/SETUP.md               new-machine setup guide
```

## Per-project customization

Create `<project>/.claude/PROJECT_NOTES.md` (working branch, test commands, commit conventions, ...).
Every agent reads it first, and it overrides the defaults.

## Cost analysis

```bash
python3 -I .claude/hooks/analyze.py .
```

## Updating

`git pull` in this repo, then re-run `./install.sh <project>` (overwrites agents/hooks, merges settings).
