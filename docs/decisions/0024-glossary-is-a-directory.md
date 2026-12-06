# 0024 — The glossary is a directory, one file per term

[README](../../README.md) · [Decisions](index.md)

**Status:** accepted (2026-12-06)

## Decision
A project's glossary is always a directory — `base_docs.glossary` points to
it, `docs/glossary/` by default — holding one file per term and an
`index.md` that helps navigate it: a **When to consult** line and one row
per term with its meaning and what to avoid. The validator refuses a
glossary that is a single file, or a directory without its index; the
directory's index rule already requires the index to link every term. The
adapter still says *where* the directory is: this fixes its shape, not its
place, so [0009](0009-progressive-context.md) stands.

## Alternatives considered
- **A single `glossary.md` table**, as before: simple while it holds a
  dozen terms, but it grows with the project, every role reads it whole to
  find the one word it needs, and two changes to different terms conflict in
  the same file.
- **Either shape, chosen by the project**: the skills and the validator would
  have to handle both, and a project would drift from one to the other
  without anyone deciding it.
- **A generated glossary** (terms in frontmatter, the index built by a
  script): one more tool for a document whose index is a list of links the
  validator already checks.

## Why
The glossary is the one base document every role reads, on every task, to
name things — and each task needs a few of its terms. A file per term is
progressive disclosure ([0009](0009-progressive-context.md)) applied to it,
the same shape standards, smells and decisions already have; the index is
what makes the whole list scannable without opening each file. Making it the
only shape means every project, skill and review can rely on it.

## Consequences
- A project with a single-file glossary fails `sanchin check` until it
  splits it. `init` offers the split, never doing it unasked, and the
  glossary's terms and wording carry over unchanged.
- `init` creates the glossary as a directory with its index, and one file
  per term it grills out of the user.
- An adapter whose `base_docs.glossary` names a missing path is not an
  error: the project may not have written its glossary yet.
