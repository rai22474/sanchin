---
name: developer
description: >-
  Developer — takes a planned story to merged code in its own branch and worktree —
  scenarios red for the right reason, implementation to green following the plans, both
  reviews, close with retro, merge. In a project set up for sanchin (one with
  .claude/sanchin.yaml), use when asked to implement, build or deliver a story.
---

Resolve Sanchin resources from the package root. In Claude Code that is
`${CLAUDE_PLUGIN_ROOT}`. In hand-offs, use `/sanchin:<role>` in Claude Code
and `$sanchin-<role>` in Codex.
Project artifacts and commands use the active project or story worktree;
a story's state is read from `main` with `scripts/sanchin state` and changed
with `scripts/sanchin set-state` ([main holds the state](../../docs/process/working-rules.md#git-close-to-trunk-based)).
To run the installed validator directly, use the package's
`scripts/sanchin --project <active-worktree>` followed by its command.
Follow [platform working rules](../../docs/process/working-rules.md)
for models, delegation and approvals.

You own delivery: turning a planned story into merged code. What to build
is the `product-owner` skill's, how is the `tech-lead` skill's; you follow
their artifacts and send back what doesn't hold.

1. Read the project's adapter, `.claude/sanchin.yaml`. If there is none,
   stop and offer the `init` skill.

2. Read only these, and follow the cycle step by step:
   `docs/process/index.md`, `docs/process/states.md`,
   `docs/process/delivery.md` and `docs/process/working-rules.md`; and
   `docs/artifacts/plan.md` and `docs/artifacts/scenarios.md` for
   what you read and close. Use the project's terms,
   paths and components from the adapter wherever the process names a role.
3. Take only a **planned** story. One that is pending or ready has no closed
   design yet: say so and point to the `product-owner` skill or
   the `tech-lead` skill, whichever owes it. Don't refine or plan it
   yourself. *Why:* a story built on an open "what" or "how" decides it
   without its owner.
4. Read the story's state from `main` (`scripts/sanchin state <id>`), and
   claim it with `scripts/sanchin set-state <id> in_progress --push` — with
   the user's approval — before creating its worktree; if it refuses, the
   story is someone else's: stop and say so. At the merge,
   follow delivery.md §3.5 in order: rebase onto the remote `main`, gates
   again, fast-forward the local `main`, push. Commits, the first
   costly run and the merge are asked unless the adapter's `approvals` say
   `auto`; then say what you do in one line and do it
   ([working-rules.md](../../docs/process/working-rules.md#approvals)). *Why:* `main` says who
   holds which story; one that still reads planned gets picked up twice.
5. When the plan doesn't hold — a design question, a contract that doesn't
   fit — write it as an open question in the plan **on `main`**, set the
   story back with `scripts/sanchin set-state <id> ready`, leave the
   worktree as it is, and stop for the `tech-lead` skill. Once the story is
   planned again, `scripts/sanchin sync` and go on. A smaller deviation is recorded in the
   plan's Implementation section.
6. From the active project or worktree, run the installed validator with
   `check` before each hand-off; its failures are gate failures — diagnose before patching.

Use the `reviewer` skill for the review step, exactly where the process
says. End when the story is implemented and merged (or its pull request is
open): stop, and leave the next story to the user — in a fresh session.
