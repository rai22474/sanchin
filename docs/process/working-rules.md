# Working rules

[README](../../README.md) · [Docs](../index.md) · [Process](index.md)

## Pacing

- Inside a cycle the user started, when a step finishes cleanly and the
  cycle defines the next one, proceed — don't ask "what next?". Stop at the
  cycle's end, at a decision only the user can make, and for the approvals
  below. *Why:* starting the cycle already gave the direction; ending it
  hands the next decision back.
- Put every judgement call to the user as selectable options, the
  recommended one first, each with its trade-off. Use a numbered list if
  the client offers no selection tool. *Why:* the user picks faster than they
  type, and needs the alternatives to judge the recommendation.

## Grills

- **Claude Code:** invoke `mattpocock-skills:grilling` with the Skill tool
  before the first question. If the plugin dependency is missing, stop
  and report it.
- **Codex:** map the decisions as a tree. Inspect the repository for
  answers it already contains. In each round ask the decisions that can
  be answered now, with the recommendation and trade-off for each. Update
  the tree after every answer and open the questions those answers make
  possible. When no decisions remain, summarize the agreed outcome and
  ask the user to confirm it before writing the artifact.
- Use that format for every grill, including each product level, technical
  planning and architecture. A round can span several prompts when the
  interface limits how many questions can be asked at once.

## One session per cycle

- Start each cycle — refinement, planning, delivery, architecture — in a
  fresh session. *Why:* the roles hand over through
  artifacts on `main`, not through the chat; a session that carries the
  earlier cycles re-reads all of them on every call, paying for context the
  next role doesn't use and letting a decision made in chat stand in for
  one that should be in the artifact.
- The Claude Code plugin's prompt hook enforces it: invoking a role's skill in a
  session where another role's skill already ran is blocked with a reminder
  to `/clear` (the reviewer, `/sanchin:init` and `/sanchin:trust` are not
  cycles and pass). The adapter's `session.fresh_per_cycle` turns it to a
  warning (`warn`) or off (`off`).
- In Codex, start a new session at the hand-off. This distribution does
  not install a session hook or enforce `session.fresh_per_cycle`.

## Models

- In Claude Code the adapter's `models` names a model per role (`product_owner`,
  `tech_lead`, `developer`, `architect`, `maintainer`, `reviewer`, `coach`):
  `opus`, `sonnet`, `haiku`, `fable` or `inherit` (the default: the
  session's model).
- **Sub-agents** a role dispatches run on that role's model; the reviewer's
  on `models.reviewer`.
- **The session itself** can't be switched by a skill for longer than a
  turn, and a cycle lasts many. So the role checks it when it starts: on
  another model, it says so in one line — naming `/model <model>` — and
  goes on; the user interrupts to switch. It doesn't ask: the answer was
  the same every time, and a stop that always gets it costs a round trip. *Why:* deciding roles (product owner, tech lead,
  architect) pay for judgement; delivery follows a closed plan, and its
  output is most of a story's cost.
- In Codex, choose the model in the client. The Claude model names in
  `models` have no effect there.

## Delegation

Use sub-agents for the specified briefs when the client allows delegation.
Otherwise do the briefs as separate passes in the current session. In
delivery, work through component plans in order on the story's branch when
you cannot delegate. Keep each plan's scope and verify acceptance across
components after integrating them.

## Generic review

In Claude Code, run `/mattpocock-skills:code-review` as the first review.
In Codex, make a separate pass over the same diff for general correctness
and maintainability before the project review. Look for regressions,
missing error handling and gaps in test coverage. Cite the source lines
and label these findings `generic-standards` or `generic-spec` before
checking project standards and the story's spec.

## Long and costly runs

- Ask before entering a fix cycle around a costly suite (containers, paid
  model calls): the first run for a story, or the first after an unrelated
  failure. Re-running inside that cycle doesn't need asking again. With
  `approvals.costly_runs: auto` ([approvals](#approvals)), say in one line
  what runs and run it.
- Run targeted scenarios first; the full suite only once the design is
  closed, and never while known failing issues are still open.
- When a full run is the gate, stop at the first failure and diagnose;
  discard the partial summary of a killed run. *Why:* a red suite already
  fails the gate; the rest adds cost and no decision.
- Launch anything over about an hour detached and watch its log. *Why:*
  background-task limits are shorter than long runs, and a kill skips
  cleanup traps.

## Git: close to trunk-based

`main` is the trunk, and everything reaches it soon. A story's branch and
worktree stand in for a developer's own machine: they isolate one agent's
work from another's, not one release from another. They live as long as
the story — one short increment — and are merged into `main` and removed
when it closes. *Why:* a branch that lives longer than a story drifts from
`main`, and its merge becomes a project of its own; small stories merged
often keep every agent working on the code as it is.

- Product and planning artifacts (stories, scenarios tagged `@pending`,
  plans, milestones, decision records) and story state changes go straight
  to `main` as each cycle ends, with the user's approval
  ([approvals](#approvals)). *Why:* they change
  no behaviour — `@pending` keeps the build green — and every role and
  session reads `main`.
- **`main` holds the state.** A story's state is what the local `main` has
  committed: read it with `scripts/sanchin state`, never from a worktree's
  checkout. Change it only with `scripts/sanchin set-state <id> <state>`,
  which commits that change on `main` — in the checkout that has `main`,
  derived files regenerated in the same commit — and refuses a move
  [states.md](states.md) doesn't allow, such as claiming a story already
  in progress. Then it rebases the current worktree onto `main`.
  *Why:* a worktree is a snapshot of `main` from when it was branched; its
  copy of every other story ages from then on, and a session that reads it
  can take a story someone else holds
  ([0023](../decisions/0023-main-holds-the-state.md)).
- **Claim before refining or planning.** Before the product owner refines
  an existing story, or the tech-lead plans one, check it on `main`
  (`scripts/sanchin state <id>`) and claim it from the worktree's branch
  with `scripts/sanchin claim <id> --push`. A claim writes the story's
  `holder` on `main`; another session's claim is refused, and so is its
  state move. The holder's hand-off (`set-state`) clears it;
  `scripts/sanchin release <id>` drops a claim without a move (`--force`
  for someone else's, with the user's say). Delivery claims by moving the
  story to in progress. *Why:* refining and planning take hours too, and
  two sessions on one story write two answers to the same question.
- **Worktrees follow `main`.** Run `scripts/sanchin sync` when a session
  starts in a worktree and before each hand-off: it rebases the branch
  onto the local `main` (a dirty, pushed or conflicting branch is left as
  it is, and reported). The Claude Code plugin runs it at session start;
  the adapter's `session.sync_on_start` turns that to a warning (`warn`)
  or off (`off`). Product and planning work done in a worktree reaches
  `main` with `scripts/sanchin sync --publish`, a fast-forward that
  accepts only docs and feature files; code reaches it only through the
  merge. *Why:* a branch that lags `main` hides the decisions taken since,
  and artifacts left on a branch are invisible to every other session.
- `main` is kept green: the local gates run before a merge, on the branch
  rebased onto the remote `main`, and a red `main` is fixed before anything
  else is merged.
- History stays linear: a branch is rebased onto `main` and fast-forwarded
  into it, never merged from `main` into the branch. *Why:* merge commits
  from `main` into a branch hide what the branch changed and break bisect.
- Commit with an explicit pathspec on `git commit` itself, and check
  `git show --stat HEAD` afterwards. *Why:* other sessions may have staged
  their own changes; a plain commit takes the whole index.

## Approvals

The adapter's `approvals` let the user approve, once and in writing, the
steps that otherwise stop a cycle to ask
([adapter.md](../adapter.md#fields)). Each is `ask` (the default) or `auto`:

| Action | With `auto`, done without asking |
|---|---|
| `commit` | the commits the process prescribes: a cycle's artifacts and state changes on `main`, and the story's commits on its branch — each with an explicit pathspec; and the push of a claim (a story or issue set in progress) |
| `costly_runs` | the first run of a costly suite in a story's fix cycle |
| `merge` | integrating a closed story the way `merge` says — rebase onto the remote `main`, gates, fast-forward the local `main`, push, check CI, remove the worktree; or push the branch and open the pull request — only with every local gate green |

With `auto`, say in one line what you are doing and do it; anything that
doesn't fit the row — a commit outside the process, a push without green
gates, a force push — is still asked. *Why:* in a delivery cycle the plan
is closed and these answers never changed; the stops cost round trips and
attention, and the user who wants them keeps `ask`.

**Only the user sets approvals.** Show the line the user can write.
Claude Code's adapter guard blocks agent edits to this section. Codex uses
the same process rule. The client and the workspace still govern tool
permissions and their own approval prompts on both platforms.

## Non-negotiable boundaries

- Ask before committing, merging into `main` and pushing, except as the
  adapter's `approvals` allow ([approvals](#approvals)). Always ask before
  touching live deploy configuration.
- After pushing, check the actual CI result — a push that returned 0 is not
  a green pipeline.
- A sub-agent's report is not user approval for anything.
