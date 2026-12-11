# 3. Delivery cycle

[README](../../README.md) · [Docs](../index.md) · [Process](index.md)

`developer`, on a planned story.

## 3.1 Start

Claim the story: `scripts/sanchin set-state <id> in_progress --push`, with
the user's approval ([`approvals.commit`](working-rules.md#approvals)). It
commits just that on `main`, pushes it, and refuses if `main` already
reads the story in progress. Then create the story's branch and worktree
from that commit. Everything below happens in the worktree, kept rebased
on the local `main` (`scripts/sanchin sync`). *Why:* `main` says who holds which story — a story that still
reads planned there gets picked up twice. A claim that stays in a local
`main` is seen only by the sessions on that machine. Several sessions can
work in one repository at once, so a shared working tree would mix their
changes into each other's commits.

## 3.2 Scenarios red

Write the steps behind the story's scenarios and apply the delta's changes
(~) and removals (−). A removed scenario may stay in its feature tagged
`@deprecated`, which the runner skips ([scenarios.md](../artifacts/scenarios.md)):
the story that wrote it isn't edited. Run the story's scenarios — including the
`@pending` ones — once, red.

- **Run the `@pending` scenarios without dropping the tag**: with the
  adapter's `scenarios.run_pending` command, or by overriding the runner's
  tag filter (pytest: `-m pending`, which wins over `-m 'not pending'` in
  `addopts`). The tag comes off only in the close commit (§3.5). *Why:*
  dropping it earlier leaves commits on the branch where `check` fails,
  and a branch whose history is red can't be bisected.

- A scenario must fail because nothing implements the behaviour yet, not
  because a step is missing or doesn't parse. **A scenario that passes in
  red is not a guard**: strengthen it until it fails for the right reason.
  *Why:* a scenario that passes without the change can't tell before from
  after; negative outcomes ("nothing is created") are the ones that most
  easily pass empty.
- A scenario that can't be made to fail for the right reason is a spec
  problem: back to the product owner.

## 3.3 Green

With several plans, each goes to its own sub-agent, in parallel, in a
worktree branched from the story's branch, touching only its component;
the main session merges them into the story's branch and runs the
acceptance scenarios there, since they cross components. If delegation
is unavailable, work through plans in order as described in the
[delegation rules](working-rules.md#delegation).

- **Load the standards first**, through the project's index of standards
  ([context.md](../context.md)). A sub-agent gets the list of files that
  apply in its prompt. *Why:* nothing loads them automatically.
- **Mirror the leanest existing sibling** implementation, and check every
  module the change creates or grows against the project's design smells
  yourself, applying each smell's general test, not the shape of its
  example. *Why:* copying a sibling copies its smells, and gates don't see
  design smells; the review is the second net, not the first.
- **Follow the plan; record every deviation** in its Implementation
  section. A deviation that changes the design goes back to the tech-lead.
- In Codex, run the configured [edit checks](../gates.md#edit-checks-in-codex)
  on changed files before committing.
- **Run every local gate before calling it green** ([gates.md](../gates.md)),
  **after committing on the story's branch**: `scripts/sanchin git-hook
  pre-push` and the project's own gate script, over the commit. *Why:* CI
  is the last net, not the first place a failure is seen; and some gates
  (mutation, anything scoped by `git diff` against `main`) see only what is
  committed, so a run over uncommitted work passes without checking it.
- **On any gate failure, diagnose before patching**: find the root cause
  and state it (what failed, the real cause, the proposed fix) before
  touching code. A mechanical, unambiguous fix (a typo, a name collision)
  can be stated and applied in one step, flagged as such; anything touching
  business logic waits for confirmation. If a fix doesn't resolve the
  failure, go back to diagnosis. *Why:* patches layered on an unconfirmed
  diagnosis spiral away from the cause.

## 3.4 Reviews

Right after committing on the story's branch, `reviewer` over the
diff from the branch point. Start with the
[generic review](working-rules.md#generic-review), then report findings
specific to the project that it did not cover. Every finding is written into the plan's review section with its
**source** label.

*Why the label:* it is the only way to know later what each review adds,
and whether both are worth their cost ([improvement.md](../improvement.md)).

**Fixing a finding:** restate it in one sentence and check the diff against
that sentence — not "does it still pass" but "has this stopped being true".
*Why:* a fix can touch a symptom next to the finding and leave every test
green.

## 3.5 Close, retro and merge

Address real findings, re-run the gates and the scenarios the fix touches,
and commit on the story's branch. In that same commit:

- drop the `@pending` tag from the story's scenarios;
- set the story to implemented, with its date (and close any issue it
  resolves);
- regenerate the derived files: the milestone tables, the superseded-by
  table, and the adapter's `generate` commands;
- write the delivery retro in the plan's **Retro** section (*Delivery*,
  [improvement.md](../improvement.md)).

Then, with the user's approval
([`approvals.merge`](working-rules.md#approvals)), integrate the story's
branch the way the adapter's `merge` says ([adapter.md](../adapter.md)):

- **`local`** (the default), in this order:
  1. Fetch, and rebase the story's branch onto the remote `main`. If the
     local `main` has commits the remote lacks (another session's claim,
     say), push those first; never leave them behind.
  2. Re-run the local gates and the story's scenarios on the rebased
     branch. *Why:* the branch was green on an older `main`; what reaches
     `main` must be green on the current one.
  3. Fast-forward the local `main` to the branch (`git merge --ff-only`),
     and push `main`. *Why:* a fast-forward keeps one straight history and
     keeps the local `main` equal to the remote; pushing the branch straight
     to the remote `main` leaves the local one behind.
  4. Check that CI actually passed, and remove the worktree.
- **`pr`**: push the branch and open a pull request whose body is the
  story, its plans and the review findings with their outcome; check that
  CI actually passed on it, and stop — merging is the team's step. Remove
  the worktree once it is merged. A finding raised on the pull request is
  fixed on the branch the same way as in 3.4, and counts as an escaped
  finding in the retro. *Why:* where `main` is protected or others review,
  the pull request is the team's gate; the local reviews feed it instead of
  replacing it.

With `verified` on ([0025](../decisions/0025-verified-in-production.md)),
the story is implemented here, not done: after the deploy, check the
change in production and run `sanchin set-state <id> verified` on `main`.
A milestone closes only then.

Stop. The next planned story, or the roadmap, is the user's choice.
