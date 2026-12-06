# 0023 — `main` holds every story's state; worktrees follow it

[README](../../README.md) · [Decisions](index.md)

**Status:** accepted (2026-12-06)

## Decision
A story's state is what the local `main` has committed, and nothing else.
A session reads it with `sanchin state`, never from its worktree's
checkout. Every state change is made with `sanchin set-state`, which
commits it on `main` in the checkout that has `main`, regenerates the
derived files in the same commit, allows only the moves of
[states.md](../process/states.md), and then rebases the current worktree
onto `main`. A claim is pushed (`--push`), as before.

A worktree follows `main`: `sanchin sync` rebases its branch onto the
local `main`, and the Claude Code plugin runs it when a session starts
(`session.sync_on_start: rebase | warn | off`). A branch that holds only
artifacts — docs and feature files, the product and planning work — reaches
`main` with `sanchin sync --publish`, a fast-forward; a branch with code
reaches it only through the merge of [delivery.md §3.5](../process/delivery.md#35-close-retro-and-merge).

This extends [0006](0006-plans-worktrees-merge.md): one worktree per story
and the local merge stay as they are.

## Alternatives considered
- **Rules only, no commands**: the rule "claim on `main`" already existed,
  and sessions still read stale states — each improvised how to commit on
  `main` from a worktree, and product work stayed on branches.
- **A lock file or a holder field outside git**: another source of truth
  next to `main`, which every role would have to keep in step with it.
- **Plumbing commits on `main` without its checkout**: no checkout to
  disturb, but the checkout that has `main` would then show the change as
  undone in its working tree.
- **Rebase in the prompt hook of each role**: a session that runs no role
  command still reads stale states; the session start covers every session.

## Why
Parallel sessions read the state of a story to decide whether to take it.
A worktree is a snapshot of `main` at the moment it was branched, so its
copy of every other story ages from then on; a session that reads it can
pick up a story someone else holds, or refine one already planned. One
source — the local `main` — read the same way by every session, and a
state change that can't skip a step or happen twice, remove the guessing.
A command does what a rule only asks: the move is the same in every
session, and the validator, not the agent, refuses a second claim.
