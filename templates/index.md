# Templates

[README](../README.md) · [Docs](../docs/index.md)

Starting points `init` copies into a project that has none,
translated to the project's language and terms. Formats and rules:
[artifacts/index.md](../docs/artifacts/index.md).

| Template | What it contains | When to use it |
|---|---|---|
| [story.md](story.md) | Frontmatter, criteria with a doubt marker, supersedes line, scenario delta, out of scope. | Every new story. |
| [plan.md](plan.md) | The eleven plan sections, constitution checklist and retro included. | Every plan, one per component a story touches. |
| [issue.md](issue.md) | Symptom, root cause, workaround, goal, retro. | Every bug, in the bug lane. |
| [glossary-index.md](glossary-index.md) | The glossary's index: when to consult it, one row per term with meaning and what to avoid. | Once, as `index.md` of the glossary directory. |
| [glossary-term.md](glossary-term.md) | One term: meaning, what to avoid, related terms. | Every new term, one file each. |
| [epic.md](epic.md) | Epic with its ordered narratives; generated state. | With the epic layer on. |
| [narrative.md](narrative.md) | One vertical slice and its stories; generated state. | With the narrative layer on. |
| [milestone.md](milestone.md) | Objective, state line and the generated stories table. | With the milestone layer on: the roadmap. |
| [sanchin](sanchin) | The project wrapper locates the [installed validator](../docs/validator.md#commands) and sets `--project` to the target worktree. | The init skill writes it as `scripts/sanchin` for Git hooks and scripts. |
| [sanchin.yaml](sanchin.yaml) | The minimal adapter: no layers, one component. | A new project without docs; init fills it in. |
