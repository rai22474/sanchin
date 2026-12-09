<p align="center">
  <img src="assets/logo.svg" alt="sanchin" width="160">
</p>

<h1 align="center">sanchin</h1>

<p align="center"><b>A reproducible, spec-first development process for Claude Code and Codex.</b><br>
Executable specs · validated artifacts · deterministic gates · a wiki as memory, disclosed progressively.</p>

<p align="center">
  <a href="https://github.com/rai22474/sanchin/actions/workflows/ci.yml"><img src="https://github.com/rai22474/sanchin/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/version-0.2.2-orange.svg" alt="version 0.2.2">
  <img src="https://img.shields.io/badge/Claude%20Code%20%2B%20Codex-supported-8A2BE2.svg" alt="Claude Code and Codex">
</p>

---

sanchin is a shared development process, distributed as a Claude Code plugin
and as repo-local skills for Codex. It runs the same process on every story,
in every project. A product owner grills the mission into epics, narratives
and stories with you and places them in a roadmap. A tech-lead designs each
story, one plan per component. A developer makes its
scenarios red, then green, through two reviews and a retro that feeds the
process itself; an architect turns technical ideas into decision records. A
validator and deterministic gates check every hand-off, so the process holds
whether or not the agent remembers it.

### Specs that don't rot

The first study of spec-driven development in practice — 21 practitioners
and 266 active repositories — finds that specs which mix intent with
implementation detail go stale, and that spec and code are checked against
each other only when a change is finished, not as they evolve
([Agarwal et al., 2026](https://arxiv.org/abs/2608.25202)). sanchin is built
against exactly that:

- **Intent and detail are kept apart.** A story says only the "what"; the
  "how" lives in its plans, which are frozen when the story closes and never
  maintained as a second description of the code.
- **The current spec is executable.** How the system behaves today is its
  feature files, which the tests run — not prose someone keeps true by hand.
- **Specs are checked at hand-offs.** The validator checks scenario
  traceability, unresolved doubts, plan completeness and closed records.
  It can run in Git hooks and CI. The Claude Code plugin also checks
  edited files.

And it isn't waterfall in Markdown. Phases only feel heavy when what flows
through them is big; in sanchin each story is a short, SMART increment —
days from ready to merged — so the cycles turn over as fast as the work
does.

It grew inside a real multi-service project. Everything specific to that
project went into an **adapter**; what is left is the process.

### Where to start

| If you want to… | Read |
|---|---|
| Try it now | [Quickstart](#quickstart) |
| Use Codex | [Codex setup](docs/codex.md) |
| Understand the process | [docs/process/](docs/process/index.md), then [docs/artifacts/](docs/artifacts/index.md) |
| Configure a project | [docs/adapter.md](docs/adapter.md) |
| Bring it into an existing repo | [docs/adopting.md](docs/adopting.md) |
| See everything | [docs/index.md](docs/index.md) · [Documentation](#documentation) |

## Contents

- [Quickstart](#quickstart)
  - [Codex](#codex)
  - [Claude Code](#claude-code)
- [How it works](#how-it-works)
  - [The four pillars](#the-four-pillars)
  - [The wiki: the project's memory](#the-wiki-the-projects-memory)
  - [The process](#the-process)
  - [Short, SMART increments](#short-smart-increments)
  - [Roles](#roles)
- [Configuration](#configuration)
- [Validator and gates](#validator-and-gates)
- [How it compares](#how-it-compares)
- [Design decisions](#design-decisions)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [Why "sanchin"](#why-sanchin)
- [License](#license)

## Quickstart

Both installations use Git and the same [validator](docs/validator.md).
Install `uv` (recommended) or use Python 3 with PyYAML and
`gherkin-official`.

### Codex

With a Sanchin checkout at your chosen version, install the skills into
the target project.

```bash
/path/to/sanchin/scripts/install-codex-skills /path/to/project
```

In the target project, start Codex and invoke `$sanchin-init`. See
[Using Sanchin with Codex](docs/codex.md) for setup, role invocation and
which checks run automatically.

### Claude Code

Use [Claude Code](https://claude.com/claude-code) with plugin support.

Installing sanchin also installs its one dependency,
[mattpocock-skills](https://github.com/mattpocock/skills), whose grilling
and code-review skills run the grills and the first review. It comes from
the official marketplace, `claude-plugins-official`, which must be added:
without it sanchin installs but **does not load** (`/plugin` shows
"failed to load").

#### 1. Install

```text
/plugin marketplace add anthropics/claude-plugins-official   # skip if already added
/plugin marketplace add rai22474/sanchin
/plugin install sanchin@sanchin
```

#### 2. Initialize the project

```text
/sanchin:init
```

`init` looks at what the repository already has — stories, feature files,
plans, decision records, standards, git hooks, CI — and writes
`.claude/sanchin.yaml` with the project's own names and paths. In a new
repository it creates the minimum: base documents (grilled with you),
templates and indexes. **Nothing is moved or renamed.** It also writes
`scripts/sanchin`, a thin wrapper that runs the installed plugin's validator
from your project — in your shell, git hooks and scripts — and keeps working
when the plugin upgrades. Re-run `init` any time as a doctor.

#### 3. Approve the gates

```text
/sanchin:trust
```

Gates are shell commands, so the hook runs them only after you approve the
list — and again whenever it changes. `/sanchin:trust` shows every command
and asks you to confirm; only you can invoke it. From a shell,
`scripts/sanchin trust` does the same ([gates.md](docs/gates.md#trust)).

#### 4. Build something

```text
/sanchin:product-owner     # mission → epics → narratives → stories → roadmap
/sanchin:tech-lead         # a ready story → its plans
/sanchin:developer         # a planned story → merged code
```

Each role runs its cycle of [the process](#the-process) and stops for you.
Check the project at any time — locally, in a git hook, or in CI:

```bash
scripts/sanchin check        # the project wrapper init wrote; it finds the installed plugin
```

#### Sharing with your team

Add the plugin to the project's `.claude/settings.json` so everyone working
on it gets the same process — both marketplaces, since the dependency comes
from the official one:

```json
{
  "extraKnownMarketplaces": {
    "sanchin": {"source": {"source": "github", "repo": "rai22474/sanchin"}},
    "claude-plugins-official": {"source": {"source": "github", "repo": "anthropics/claude-plugins-official"}}
  },
  "enabledPlugins": {"sanchin@sanchin": true}
}
```

**Prefer this to a user-wide install:** projects that
don't use sanchin then never see its skills or its hook. (The role skills
only take over in a project with an adapter, but a user-wide install still
offers them everywhere.) To bring sanchin into a repository that already has
its own process, see [docs/adopting.md](docs/adopting.md).

## How it works

### The four pillars

1. **Executable specs.** Every acceptance criterion has a scenario that
   cites it and that fails for the right reason before the code exists.
   Feature files, organized by capability, are the living description of the
   system — not a prose spec someone has to keep true by hand.
2. **Validated artifacts.** Stories, plans, scenario deltas, doubt markers
   and constitution checklists are checked by a validator, not by goodwill.
3. **Deterministic gates.** What can be checked by code is checked by code,
   at the earliest level where it is cheap. See the [gate levels](docs/gates.md).
4. **A wiki as memory, disclosed progressively.** Everything the project
   decided lives in its docs — not in a chat, not in an agent's memory —
   and thin entry points and indexes that say *what* each document holds
   and *when* to read it let an agent load the ten documents its task needs
   instead of all two hundred.

And one principle that ties them together: **specs are immutable and
incremental.** An implemented story is never edited; a change is a new
story with a *supersedes* line and a scenario delta (+ / ~ / −), and the
current behaviour is whatever the scenarios — kept true by the tests — say.

### The wiki: the project's memory

An agent starts every session knowing nothing about the project. Its chat
is gone when the session ends; its private memory isn't seen by the next
session, by a sub-agent, or by a teammate. So in sanchin the project's
memory is its **wiki** — the docs in the repository — and every role writes
what it decided there, in the same commit as the work:

| What was decided | Where it is remembered |
|---|---|
| Why the product exists, what it is for | mission and vision |
| What to build, and in which order | epics, narratives, stories, the roadmap's milestones |
| How the system behaves today | the feature files — executable, kept true by the tests |
| How one story was built, and why | its plans: design, decisions, deviations, review findings |
| How the architecture is, and why it changed | decision records and the constitution |
| What went wrong, and what the process learned | issues and the retros of every cycle |

A conclusion left in a chat is lost to the next session, so the role skills
offer to record every decision and write it once the user confirms. The
wiki is versioned with the code, reviewed with it, and checked by the
validator: links resolve, `file:line` citations are current, every page is
reachable from an index.

**Progressive disclosure** is how an agent finds the right part of that
memory without reading all of it. Every entry point stays thin and points
down; every index says what each document holds and *when* to read it;
every page links back up:

```text
AGENTS.md or CLAUDE.md         points to docs/index.md
└─ docs/index.md              what each area holds, and when to read it
   └─ architecture/index.md   one line per standard: what it says, when it applies
      └─ smells/god-module.md ← the one page the task needs
         [Docs](../../index.md) · [Architecture](../index.md)   ← the way back up
```

An agent loads the ten documents its task needs, not all two hundred — so
what it reads is what was decided, not a summary of it. sanchin holds
itself to the same rule: its process is an index plus one document per
cycle, and each role reads only its own.
See [docs/context.md](docs/context.md).

### The process

```mermaid
flowchart TD
  M([mission]) --> PO["product-owner<br/>epics → narratives → stories<br/>scenarios @pending · roadmap"]
  PO -- ready --> TL["tech-lead<br/>plans per component<br/>technical grill · cross-check"]
  TL -- planned --> DV["developer<br/>scenarios red → green<br/>reviews · close · merge"]
  DV -- "review step" --> RV["reviewer<br/>project standards + story spec<br/>findings with source"]
  I([technical idea]) --> AR["architect<br/>technical grill → decision record"]
  AR -- technical stories --> PO
  B([bug]) --> MT["maintainer<br/>issue → diagnose → red → fix"]
  MT -. behaviour changes .-> PO
  MT -- "review step" --> RV
  DV -. retros .-> CO["coach<br/>rule of two → change + eval"]
```

Four cycles, one role each; a role finishes, leaves its artifacts
validated, and stops. A story's state says whose turn it is: **pending** →
**ready** (product owner) → **planned** (tech-lead) → **in progress** →
**implemented** (developer).

### Short, SMART increments

A story is the smallest change the user can see working, and it goes from
ready to merged in one short increment (`stories.increment`, e.g. 2 days).
With an agent, writing code stops being the bottleneck — verifying it is
what's left — and an agent's mistakes are plausible and compound. A short
increment bounds how much gets built on a wrong turn before a red scenario
or the user's eyes catch it, and keeps the whole story inside one session's
context.

Every story is **SMART** before it goes ready, one test per letter:

| | |
|---|---|
| **S**pecific | One behaviour for one kind of user; each criterion an observable outcome. |
| **M**easurable | Each criterion passes or fails by a scenario. |
| **A**chievable | Buildable now under the decisions in force; no doubt left. |
| **R**elevant | Its *so that* serves its narrative, and through it the mission. |
| **T**ime-bound | Fits the increment — or it is split into stories that each work alone. |

The product owner checks all five; the tech-lead re-checks *achievable* and
*time-bound* against the plans and sends back a story that doesn't fit
([process/product.md](docs/process/product.md#13-stories-from-a-narrative)).

Each step carries a *why* in [docs/process/](docs/process/index.md) — the general
reason behind it, never the anecdote that produced it, so it applies to
cases nobody has seen yet.

### Roles

| Claude Code | Codex | Role |
|---|---|---|
| `/sanchin:init` | `$sanchin-init` | Maps an existing project into the adapter (or scaffolds a new one), writes the `scripts/sanchin` wrapper, creates only what's missing, proposes gates. Re-run it as a doctor. |
| `/sanchin:trust` | — | Shows the adapter's gates and records your approval for the Claude Code edit hook. Only you can invoke it. |
| `/sanchin:product-owner` | `$sanchin-product-owner` | Grills the mission into epics, narratives and stories, writes their scenarios, places them in the roadmap's milestones, hands them over ready. Also: what to build next. |
| `/sanchin:tech-lead` | `$sanchin-tech-lead` | Takes a ready story to planned: one plan per component, technical grill, cross-check. |
| `/sanchin:developer` | `$sanchin-developer` | Takes a planned story to merged code: scenarios red, green, reviews, close, merge. |
| `/sanchin:architect` | `$sanchin-architect` | Turns a technical idea — a refactor, a new tool — into a decision record and technical stories. Also: whether an approach fits. |
| `/sanchin:maintainer` | `$sanchin-maintainer` | Fixes a bug through the short lane, or escalates it to the product owner as a story. |
| `/sanchin:reviewer` | `$sanchin-reviewer` | Reviews against the project's standards and the story's spec, without repeating the gates or a generic review. |
| `/sanchin:coach` | `$sanchin-coach` | Reads the retros, finds what keeps recurring, proposes process changes with their eval. |

None of them holds principles of its own: they read the project's mission
and vision, stack, constitution and glossary, wherever the adapter says
they are.

## Configuration

The adapter, `.claude/sanchin.yaml`, is the only project-specific file:

```yaml
version: 1
language: en
components: [app, api]
stories:   {directory: docs/stories, glob: 'st-*.md', rules_since: '2026-11-01'}
scenarios: {globs: ['{component}/tests/features/**/*.feature']}
plans:     {directory: docs/plans, rules_since: '2026-11-01'}
gates:
  - {name: ruff, glob: '*.py', run: 'uv run ruff check {file}', level: edit}
```

`init` writes it for you; every field is documented in
[docs/adapter.md](docs/adapter.md).

## Validator and gates

Run the validator from the project through the wrapper the init skill creates.

```bash
scripts/sanchin check                    # every rule
scripts/sanchin check --only docs        # docs | stories | plans (repeatable)
scripts/sanchin roadmap [--write]        # check / regenerate the milestone tables
scripts/sanchin superseded [--write]     # print / rewrite the superseded-by table
scripts/sanchin gates --level pre-push FILE…   # run the project's gates of one level
scripts/sanchin git-hook pre-commit|pre-push   # the body of a git hook
scripts/sanchin trust                    # approve gates for the Claude Code edit hook
scripts/sanchin state [ID…]              # each story's state as the local main has it
scripts/sanchin set-state ID STATE       # commit one state change on main (--push for a claim)
scripts/sanchin claim ID / release ID    # hold a story while refining or planning it
scripts/sanchin sync [--publish]         # rebase this worktree onto main (and publish artifacts)
```

Exit code `0` means clean, `1` rule violations, `2` a missing or invalid
adapter. Run it at hand-offs and wire it into Git hooks and CI. Claude
Code also has an edit hook. See [docs/validator.md](docs/validator.md) for
the rules and a pinned CI step, and [docs/gates.md](docs/gates.md) for the
four gate levels.

## How it compares

sanchin borrows from [Spec Kit](https://github.com/github/spec-kit) and
[OpenSpec](https://github.com/Fission-AI/OpenSpec), and parts ways where
experience on a real project pointed elsewhere.

| Idea | Spec Kit | OpenSpec | sanchin |
|---|---|---|---|
| Where the current spec lives | Spec documents | `openspec/specs/`, prose merged from deltas on archive | **Executable feature files**; no prose spec to keep true |
| Changing behaviour | New spec | Delta (ADDED / MODIFIED / REMOVED) merged into the spec | New immutable story with *supersedes* + scenario delta, checked against the feature files |
| Ambiguity | `[NEEDS CLARIFICATION]`, `/clarify` | `/opsx:explore` | Doubt markers, answered in a functional grill, **blocked by the validator** |
| Principles | Constitution + plan gates | Free-form `context` in `config.yaml` | Constitution checklist in every plan, exceptions tied to decisions; mission, vision, stack and glossary as separate documents |
| Consistency across artifacts | `/analyze` | `/opsx:verify` | Cross-check before code, a spec review after it, and the validator on every save |
| Verification | Checklists | `validate` | Validator + four gate levels + scenarios red before green |
| Context for the agent | Templates | Project context | The wiki as the project's memory, disclosed progressively: indexes with *what* and *when*, checked |
| Improving the process | Extensions, presets | Schemas | Retro per story, rule of two, **eval-tested skills**, a coach |
| Bugs | Bug extension | — | Short lane with an escalation rule |

What sanchin deliberately does **not** take: a hand-maintained living spec
(the scenarios are it), an archive of change folders (stories and plans
already record each change), and a fixed folder layout (the adapter maps
whatever the project has).

## Design decisions

sanchin records its own decisions the way it asks projects to. Full records
in [docs/decisions/](docs/decisions/index.md).

<details>
<summary>All 22 decisions, with their one-line why</summary>

| | Decision | Why |
|---|---|---|
| [0001](docs/decisions/0001-plugin-and-adapter.md) | A plugin for the process, one adapter per project | A copied template can't receive improvements; a pinned plugin can. |
| [0002](docs/decisions/0002-executable-scenarios.md) | Executable scenarios are the living spec | A spec the tests run can't silently become false. |
| [0003](docs/decisions/0003-immutable-incremental-stories.md) | Stories are immutable and incremental | History is added to, never rewritten. |
| [0004](docs/decisions/0004-story-core-optional-layers.md) | Story at the core; epics, narratives, milestones optional | Ceremony for small projects, discipline for large ones. |
| [0005](docs/decisions/0005-story-order.md) | Functional grill first, red once, cross-check before code | Each check where it is cheapest. |
| [0006](docs/decisions/0006-plans-worktrees-merge.md) | One plan per component, one worktree per story, local merge (or a pull request) | A contract written twice diverges; shared working trees mix commits. |
| [0007](docs/decisions/0007-validator.md) | Built-in validator rules, configurable values | Same guarantees everywhere, no checker to rewrite. |
| [0008](docs/decisions/0008-deterministic-gates.md) | Gates at four levels; broken twice → a gate | A rule in a prompt is enforced only as well as the prompt is read. |
| [0009](docs/decisions/0009-progressive-context.md) | Progressive context: format, not layout | Adoption shouldn't be a migration. |
| [0010](docs/decisions/0010-doubt-markers.md) | Doubts are marked, and block the story | An agent asked to fill a gap invents something plausible. |
| [0011](docs/decisions/0011-constitution-checklist.md) | Plans answer the constitution as a checklist | Records that every rule was looked at. |
| [0012](docs/decisions/0012-two-reviews-measured.md) | Two reviews, measured by source | Whether the second earns its cost is a question for data. |
| [0013](docs/decisions/0013-bug-lane.md) | A short lane for bugs, with escalation | Most bugs don't need two grills; the ones that do are stories in disguise. |
| [0014](docs/decisions/0014-role-skills-without-principles.md) | Role skills without principles of their own | Copied principles go stale and argue against the project. |
| [0015](docs/decisions/0015-continuous-improvement.md) | Retro per story, rule of two, eval-driven skill changes | Skills drift like code unless tested like code. |
| [0016](docs/decisions/0016-general-whys.md) | Every rule carries a general why | Anecdotes are matched by shape; reasons generalize. |
| [0017](docs/decisions/0017-english.md) | sanchin in English, projects in their own language | Widest common language for the shared process. Each team keeps its words. |
| [0018](docs/decisions/0018-depend-on-mattpocock-skills.md) | Depend on mattpocock-skills for grills and the generic review | A step that runs only if a plugin happens to be installed isn't reproducible. |
| [0019](docs/decisions/0019-roles-per-cycle.md) | Four cycles, one role each, five story states | Each hand-off is a decision with an owner; the state says whose turn it is. |
| [0020](docs/decisions/0020-short-increments-smart-stories.md) | Short increments, SMART stories | An agent writes faster than anyone can check; a short increment bounds what is built on a wrong turn. |
| [0021](docs/decisions/0021-wiki-as-memory.md) | The wiki is the project's memory | Sessions start cold and chats are lost; what isn't written in the repository isn't remembered. |
| [0022](docs/decisions/0022-claude-code-and-codex.md) | Distribute the shared process in Claude Code and Codex | Each client loads the same process through its own entry points. |
| [0023](docs/decisions/0023-main-holds-the-state.md) | `main` holds every story's state; worktrees follow it | A worktree's copy of a story ages from the moment it was branched. |
| [0025](docs/decisions/0025-verified-in-production.md) | A story can be done only once it is proven in production | Merged and green is not working for the user; a milestone closed on the merge reports progress nobody has seen. |

</details>

## Documentation

The full index lives in [docs/index.md](docs/index.md). New to sanchin?
Read [process/](docs/process/index.md) → [artifacts/](docs/artifacts/index.md) →
[adapter.md](docs/adapter.md) → [adopting.md](docs/adopting.md), in that order.

| Document | For |
|---|---|
| [process/](docs/process/index.md) | The four cycles, one document each, plus story states, the bug lane and working rules — each role reads only its own. |
| [artifacts/](docs/artifacts/index.md) | Base documents, stories, scenarios, plans, layers and roadmap, issues — one document per format. |
| [codex.md](docs/codex.md) | Install, use and update Sanchin in Codex. |
| [adapter.md](docs/adapter.md) | Every field of `.claude/sanchin.yaml`. |
| [validator.md](docs/validator.md) | Validator commands, rules, hooks and CI. |
| [gates.md](docs/gates.md) | The four gate levels and how to declare a project's gates. |
| [context.md](docs/context.md) | The wiki as the project's memory, and progressive disclosure: entry points, indexes, navigation. |
| [improvement.md](docs/improvement.md) | Retros, the rule of two, evals, the coach, releases. |
| [adopting.md](docs/adopting.md) | Bringing sanchin into an existing project. |
| [decisions/](docs/decisions/index.md) | sanchin's own decision records. |
| [templates/](templates/index.md) · [evals/](evals/README.md) | Starting points, and the skills' own tests. |

## Contributing

sanchin runs its own process on itself: its docs are checked by its own
validator ([.claude/sanchin.yaml](.claude/sanchin.yaml)), and a skill
change starts with an eval that fails today
([improvement.md](docs/improvement.md)).

```bash
# Validator unit tests
PYTHONPATH=scripts:tests uv run --no-project --with pyyaml --with gherkin-official==42.0.1 python3 -m unittest discover -s tests

# The repo's own docs
scripts/sanchin check

# Claude Code skill evals, with a no-plugin baseline (needs a sandbox; see evals/README.md)
evals/run.sh --scaffold --allow-tools Bash Write Edit
```

Notable changes go in [CHANGELOG.md](CHANGELOG.md). Versions follow
semantic versioning; a change to the adapter format is a major version.

## Why "sanchin"

*Sanchin* (三戦, "three battles") is the foundational kata of Naha-te and
Gōjū-ryū: the form a karateka repeats for life, the same way every time,
until it is second nature. Sanchin applies that idea to building
software with an agent — one process, repeated the same way on every story,
in every project, and improved a little after each one.

## License

[MIT](LICENSE)
