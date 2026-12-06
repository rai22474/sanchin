---
name: maintainer
description: >-
  Fixes a known bug through the short lane — the issue is the spec, diagnose first,
  regression scenario red, fix, both reviews, close — and escalates to the product owner, as
  a story, when the fix changes user-visible behaviour, a contract between components, or
  needs a design decision. In a project set up for sanchin (one with .claude/sanchin.yaml),
  use when asked to fix a bug, an issue, a failing behaviour or a regression.
---

Resolve Sanchin resources from the package root. In Claude Code that is
`${CLAUDE_PLUGIN_ROOT}`. In hand-offs, use `/sanchin:<role>` in Claude Code
and `$sanchin-<role>` in Codex.
Project artifacts and commands use the active project or story worktree;
a story's state is read from `main` with `scripts/sanchin state` and changed
with `scripts/sanchin set-state` ([main holds the state](../../docs/process/working-rules.md#git-close-to-trunk-based)).
Follow [platform working rules](../../docs/process/working-rules.md)
for models, delegation and approvals.

1. Read the project's adapter, `.claude/sanchin.yaml` (no adapter: stop and
   offer the `init` skill). Then read only these:
   `docs/process/bug-lane.md`, `docs/process/working-rules.md`,
   and `docs/artifacts/issue.md`.

2. Find or create the issue where the adapter keeps issues
   (`base_docs.issues`), following an existing issue's structure.
   Claim it before diagnosing: set it in progress on `main`, commit just
   that and push it, then create its branch and worktree from that commit.
   *Why:* an issue that still reads open is picked up by a second session.
3. Follow the lane in order. Write the root cause in the issue before
   touching code; the diagnosis is the spec of the fix.
4. Before fixing, check the escalation rule. If it applies, say so, write
   a pending story linking the issue (no fix, no design), and hand it to
   the `product-owner` skill: the story goes through the cycles. Don't
   offer to do part of it in this lane: a smaller slice that still changes
   what the user sees is still a story. *Why:* the slice skips the same
   grills the escalation exists to keep. A part that changes nothing the
   user sees (a data-loss guard, say) may stay here — name it as such.
5. Close with the retro in the issue (`docs/improvement.md`).
