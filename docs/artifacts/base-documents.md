# Project base documents

[README](../../README.md) · [Docs](../index.md) · [Artifacts](index.md)

Every project keeps four documents the skills read instead of holding
principles of their own. The adapter says where each one is; `init`
creates the missing ones and grills their content with the user.

| Document | Says | Read by |
|---|---|---|
| Mission and vision | Why the product exists, where it is going, the design principles it names. Optionally one vision per component. | product-owner, architect |
| Stack | Languages, frameworks, test runners, external services. | developer, reviewer, init (to propose gates) |
| Constitution | Decision records, standards and design smells: the rules code must follow. Its files feed the plan's constitution checklist. | architect, developer, reviewer |
| Glossary | Domain terms and the synonyms to avoid: a directory, one file per term, with an index. | every skill, to name things the way the project does |

*Why separate documents:* each has one reader and one reason to change. A
single free-form "context" field mixes them and goes stale as a block.

## The glossary

The glossary is always a directory, never a single file: `base_docs.glossary`
points to it (`docs/glossary/`), and it holds

- **one file per term**, named after the term (`player.md`, `text-box.md`);
- **an `index.md`** that helps navigate it: one **When to consult** line, then
  one row per term linking its file, with its meaning and what to avoid
  ([catalog index](../context.md#catalog-index)).

A term's file ([template](../../templates/glossary-term.md)) has the
navigation line, the term as its title, and:

| Part | Says |
|---|---|
| **Meaning** | What the term means in this project, in one or two sentences, in the project's language. |
| **Avoid** | The synonyms nobody should use for it, each with why when it isn't obvious. |
| **Related** *(optional)* | Links to terms it is often confused with. |

The index's row repeats the term's meaning and avoid lines
([template](../../templates/glossary-index.md)), so a role can pick the word
it needs without opening every file. *Why:* a glossary is read by every
role, on every task, to name things — but each task needs a handful of
terms; one file per term lets a role open only those, a term is added,
renamed or retired in one small change that doesn't conflict with another,
and the index keeps the whole list scannable. A single file grows with the
project and is read whole each time
([0024](../decisions/0024-glossary-is-a-directory.md)).

The validator checks that the glossary is a directory with an `index.md`
that links every term ([validator.md](../validator.md#rules)); that the
index rows say what the files say is review's.
