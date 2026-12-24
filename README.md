# claude-agent-team

**A role-based multi-agent workflow for [Claude Code](https://claude.com/claude-code): plan → implement → review → ship, with the token bill in mind.**

You talk to one agent, the **planner**. It turns a request into a reviewed plan, then runs a loop of
`coder → reviewer → (fix) → …` using cheaper sub-agents for the actual work. Everything is plain Markdown agent
definitions, a few stdlib-only Python hooks and one tmux launcher: no server, no dependencies.

![Claude Code](https://img.shields.io/badge/Claude%20Code-agents-D97757)
![Python](https://img.shields.io/badge/python-3.8%2B%20stdlib%20only-3776AB)
![Shell](https://img.shields.io/badge/shell-bash%20%2B%20tmux-4EAA25)

## Why

Long agentic sessions get expensive for a boring reason: not the code the model writes, but the context it re-reads on
every turn. In a real multi-day project this setup was built for, about **85% of the token cost was cache
reads and cache writes**, and only ~15% was model output. So the design goal is *small, short-lived contexts*:

- the long-lived planner never reads code or raw test output;
- every sub-agent starts with a minimal tool set and a minimal prompt;
- work is routed to the cheapest model that can do it;
- tests run through a cached, output-trimming runner;
- you clear the session after each shipped round (the planner reminds you) instead of letting it grow forever.

## How a round works

```mermaid
flowchart LR
    U([You]) <--> P[planner]
    P -- "PLAN.md" --> C[coder]
    C -- "TASK_ID + RESUME" --> W["workers<br/>easy · medium · hard"]
    W -- "done_when verified via runtests.py" --> C
    C -- "HANDOFF.md" --> R[reviewer]
    R --> RR[review-runner<br/>tests, haiku]
    R --> RW[review-worker<br/>one code area each]
    R -- "REVIEW.md summary" --> P
    P -- "approve" --> S{{"you say 'duyệt'<br/>ship worker: clean, commit, push, merge"}}
    P -- "request_changes (max 2 rounds)" --> C
```

1. **Plan.** The planner clarifies the request, explores the code read-only, picks `test_fast` / `test_full`
   commands, and writes `PLAN.md` (3–6 tasks per round, each with a difficulty and a checkable `done_when`). It waits for
   your approval.
2. **Implement.** The coder reads one round of the plan and delegates each task to a worker chosen by difficulty. It
   verifies `done_when` itself, logs the result, and writes `HANDOFF.md` (what changed, deviations, what it is unsure about).
3. **Review.** A fresh reviewer starts the test run in the background through a small model, reads the diff starting from
   the coder's "not sure" list, fans out `review-worker`s for large diffs, **verifies every blocker before reporting it**,
   optionally screenshots the changed UI in a headless browser, and writes `REVIEW.md`.
4. **Decide.** The planner reads only the short summary at the top of `REVIEW.md`: `approve` or `request_changes`
   (up to two fix rounds, then it stops and asks you).
5. **Ship.** After you approve, a worker cleans up artifacts, runs typecheck/lint, commits (Conventional Commits),
   pushes without force, and optionally merges into the main branch. The planner then reminds you to `/clear`.

## The team

| Role | Model | Tools | Job |
|---|---|---|---|
| `planner` | opus | Read, Grep, Glob, Write, Bash, Agent, SendMessage | Clarify, plan, drive the loop. Never edits code; Bash is for read-only status checks (git status, branch, log). |
| `coder` | sonnet | Read, Edit, Write, Bash, Grep, Glob, Agent, SendMessage | Delegates tasks, verifies, writes `HANDOFF.md`. |
| `worker-easy` | haiku | Read, Edit, Write, Bash, Grep, Glob, Monitor | Mechanical edits, docs, boilerplate. |
| `worker-medium` | sonnet | same | Business logic inside one module, designed tests. |
| `worker-hard` | opus | same | Multi-module, concurrency, security, ambiguous design. |
| `reviewer` | opus | Read, Grep, Glob, Bash, Write, Agent, SendMessage | Reviews against `HANDOFF.md`, writes `REVIEW.md`. Never edits code. |
| `review-runner` | haiku | Bash, Read, Grep | Runs the test command and returns a compact result. |
| `review-worker` | sonnet | Read, Grep, Glob, Bash | Reviews one code area, read-only. |

> The agent prompts are written in Vietnamese. The workflow, file formats and tooling are language-agnostic;
> translate the `.md` files in `template/.claude/agents/` if you prefer another language.

## Cost-control features

| Feature | What it does |
|---|---|
| **Tool allowlists** | Each agent declares only the tools it needs, which shrinks the fixed context every sub-agent pays at start-up. |
| **Difficulty routing** | Tasks are labelled easy / medium / hard by the planner and routed to the matching worker. |
| **Worker reuse** | By default one worker per difficulty per round, driven by `SendMessage`. Spawning is only for parallel work or recovery, because each new worker pays a cold-start cost. |
| **Turn-limit handoff** | A worker that reaches ~25 tool calls without finishing writes `.claude/handoff/<TASK_ID>.md` and stops. The coder starts a fresh worker with `RESUME: <file>`, so the new worker pulls the state from disk and the coder never carries it. Max two continuations per task. |
| **Cached test runner** | `runtests.py` returns a short summary (result, key error lines, log tail on failure), stores the full log on disk, and serves the same command on the same code state from cache. |
| **One test run at a time** | Workers code in parallel, but tests run one by one: `runtests.py` holds a single lock per project, shared by all its git worktrees (submodules use the parent repo's lock). Waiting runs print who they are waiting for, and the wait does not count towards `--timeout`. Commands made only of typecheck/build/lint and cached results skip the queue. The lock is released if the holder dies. |
| **`.nvmrc` aware** | Puts the matching `~/.nvm` Node version first on `PATH` for the test command and its children. |
| **Clear reminder** | After a successful ship the planner reports the commit and reminds you to type `/clear`. Nothing is cleared automatically, so you decide when to drop the history. |
| **Summary-only planner** | The planner reads just the "Tóm tắt cho planner" block of `REVIEW.md`, not the diff, handoff or logs. |

## Observability

Hooks write JSONL logs under `<project>/.claude/logs/`:

| File | Content |
|---|---|
| `events.jsonl` | Raw sub-agent start/stop and tool events |
| `runs.jsonl` | One line per finished sub-agent: models, tokens, tools, duration |
| `tasks.jsonl` | One line per delegated task: difficulty, worker, model, attempt, result. Includes a fingerprint, so reused ids (`T1`) in later plans never collide. |
| `tests.jsonl` | Test duration and cache hits |

Summarize them to tune the model split:

```bash
python3 -I .claude/hooks/analyze.py .
```

`team.sh` opens a three-pane tmux dashboard:

```
┌──────────────────────────┬───────────────────────────┐
│                          │ inside the sub-agents     │
│  planner (you work here) │ (live: prompts, reads,    │
│                          │  edits, test results)     │
│                          ├───────────────────────────┤
│                          │ plan and progress board   │
└──────────────────────────┴───────────────────────────┘
```

## Quick start

```bash
git clone https://github.com/trgianghuynh1808/claude-agent-team.git
cd claude-agent-team
./install.sh --check             # verify required tools
./install.sh /path/to/project    # install into a project
cd /path/to/project && .claude/team.sh
```

Without tmux: `cd /path/to/project && claude --agent planner`.

The installer copies `agents/`, `hooks/` and `team.sh` into `<project>/.claude/`, **merges** `settings.json`
(sets `"agent": "planner"`, registers the hooks, keeps your existing config) and adds `.claude/logs/` and
`.claude/handoff/` to `.gitignore`. Re-running it is safe.

Full walkthrough from a blank machine: **[docs/SETUP.md](docs/SETUP.md)**.

### From your phone

`install.sh` also puts an `m` command in `~/.local/bin`. SSH into the machine (e.g. Termux over Tailscale) and run `m`: it
attaches to the latest team session with one pane at a time, full screen (`Ctrl+b` `Tab` for the next pane, `Ctrl+b` `z` for all
three). Optional push notifications through [ntfy](https://ntfy.sh) tell you as soon as the planner asks
you something, needs a permission, or finishes its background work; ordinary replies stay silent.
Setup: **[docs/PHONE.md](docs/PHONE.md)** (Vietnamese).

### Requirements

| Tool | Required | Used for |
|---|---|---|
| git, python3 (≥ 3.8, stdlib only) | yes | install, hooks, test runner, dashboard |
| [Claude Code](https://claude.com/claude-code) | yes | the agents themselves |
| tmux | recommended | `team.sh` dashboard |
| gh | recommended | cloning and pushing |
| Node (nvm) / playwright-cli | per project | pinned Node for tests; UI screenshots by the reviewer |

Linux, macOS or WSL.

## Per-project configuration

Create `<project>/.claude/PROJECT_NOTES.md`. Every agent reads it **first**, and it overrides the defaults:

```markdown
- Working branch: staging; main branch: main
- test_fast: npx playwright test tests/<file>.spec.ts -g "<name>"
- test_full: npm run typecheck && npm run test:unit
- Dev server for screenshots: http://localhost:5173/
- Commit: Conventional Commits, English
- Never run the whole e2e suite (takes 15+ minutes)
```

Keep it short: it is loaded by every agent, so its size is paid on every sub-agent start.

## `team.sh` options

| Variable / key | Effect |
|---|---|
| `TEAM_CMD="claude --agent planner --model sonnet"` | Use a different command in the planner pane |
| `TEAM_MOUSE=0` | Disable tmux mouse mode entirely |
| `TEAM_SELECT=0` | Start in file drag-and-drop mode instead of drag-to-select |
| `TEAM_NO_ATTACH=1` | Create the session without attaching |
| (run inside tmux) | Works from within tmux too: the current client is switched to the team session via `switch-client` |
| `Ctrl+b` `m` | Toggle between drag-to-select (copies via OSC52) and file drag-and-drop |

Mouse drag selects inside a single pane and copies to the clipboard through OSC52, so no `xclip` or `wl-copy` is needed,
but your terminal must support OSC52.

## Repository layout

```
install.sh                    installs into a project (merges settings.json, never clobbers it)
bin/m                         phone-friendly attach, installed to ~/.local/bin
template/.claude/
  agents/*.md                 the 8 agent definitions
  hooks/log.py                event / token / task logging (SubagentStart/Stop, PostToolUse)
  hooks/runtests.py           compact, cached, locked test runner
  hooks/follow-agents.py      live view inside sub-agents
  hooks/show-plan.py          progress board built from PLAN / HANDOFF / REVIEW
  hooks/notify.py             phone notification when the planner needs you (ntfy, opt-in)
  hooks/analyze.py            log summary for tuning model allocation
  settings.json               default agent = planner, hook registration
  team.sh                     tmux launcher
docs/SETUP.md                 new-machine setup and troubleshooting
docs/PHONE.md                 phone access and notifications (Vietnamese)
```

## Updating

`git pull` in this repo, then re-run `./install.sh <project>`. Agents, hooks and `team.sh` are overwritten;
`settings.json` is merged.

If a project has its own edits in `.claude/agents/` or `.claude/hooks/` (e.g. a different model per worker), re-running the
installer discards them. Compare first with `diff -r template/.claude/agents <project>/.claude/agents`, and copy only the files
you need. For notifications, that is `hooks/notify.py` plus its `Stop`, `PreToolUse` and `Notification` entries in `settings.json`.

## Design notes and limits

- The planner's Bash is limited by its prompt to short, read-only status commands (git status/branch/log, `analyze.py`). Tests, builds and anything that writes go to the coder and workers, so raw output stays out of the context that lives longest.
- The reviewer starts fresh every round, so a review is never anchored on the implementation conversation.
- Review findings of blocker/major severity are re-verified against the code before they reach `REVIEW.md`.
- Context is never cleared for you: after a ship the planner only reminds you to `/clear`, because everything it needs for the next round is already in git and `PLAN.md`.
- Cost numbers above come from one project's logs; run `analyze.py` on yours before trusting any split.
