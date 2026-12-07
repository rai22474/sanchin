# 0025 — A story can be done only once it is proven in production

[README](../../README.md) · [Decisions](index.md)

**Status:** accepted (2026-12-07)

## Decision
A project may add a sixth story state, **verified**, after implemented. It
is on when the adapter names `verified` in `stories.states`; off, the five
states of [0019](0019-roles-per-cycle.md) hold as before.

With it on:
- **implemented** still means code merged, scenarios green, retro written.
  It is no longer the end of the story.
- **verified** means the change was seen working in production. It is set
  with `sanchin set-state <id> verified` on `main`, after the deploy and
  its check, and stamps the day in `stories.keys.verified` (default
  `verified`). The validator requires that day.
- A milestone closes only when every story is verified.
- Moving to verified is not an edit of a closed record: the immutability
  check ignores the state line and the verified day.

## Alternatives considered
- **Redefine implemented as proven in production**: keeps the story open
  between merge and deploy, so its worktree and branch live on, and `main`
  no longer shows what is merged ([0023](0023-main-holds-the-state.md)).
- **An optional field on implemented stories**: no new state, but a story
  that reads implemented looks closed to every role and to the roadmap.

## Why
"Merged and green" is not "it works for the user": a deploy can fail, a
migration can differ, a config can be missing. A story and a milestone
closed on the merge report progress nobody has seen. A separate state
keeps the delivery cycle short and `main` true, and still makes the claim
"done" wait for evidence.
