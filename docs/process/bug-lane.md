# Bug lane

[README](../../README.md) · [Docs](../index.md) · [Process](index.md)

`maintainer` handles a known bug without the full ceremony:

1. **The issue is the spec**: symptom, root cause once known, goal.
2. **Claim it** as in 3.1: set the issue in progress on `main` (in the
   project's own state term), commit just that and push it, then create
   the branch and worktree from that commit. Read an issue's state from
   `main` (`git show main:<path>`), not from a worktree's copy; `sanchin
   set-state` covers stories only, so commit the claim in the checkout
   that has `main`, with a pathspec. *Why:* an issue that still reads open
   is picked up by a second session.
3. **Diagnose first**: reproduce, find the root cause, write it in the
   issue before touching code.
4. **Regression scenario red**: a test that fails because of the bug.
5. **Fix** to green, with the local gates.
6. **Both reviews**, as in 3.4.
7. **Close**: the issue is marked resolved with what resolved it, in the
   same commit; retro in the issue. Then integrate the branch as in 3.5
   (`merge: local` or `pr`).

**Escalate** when the fix changes behaviour the user sees, touches a
cross-component contract, or needs a design decision: write a pending story
linking the issue, and hand it to the product owner. *Why:* at that point
the bug is a story in disguise, and skipping the cycles skips the user.
