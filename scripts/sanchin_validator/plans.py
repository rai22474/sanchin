"""Plan rules: the minimum a plan needs at each state of its story.

For every plan a story links, when the story is planned or in progress
(the `in_progress` rule set), or implemented on or after `plans.rules_since` (plans listed in `plans.legacy` predate the
rules and are skipped):

- while the story is planned or in progress, the plan's file is named as the
  story's (`<component dir>/<story file name>`), so either finds the other —
  unless `plans.named_after_story` is false or the plan is in
  `plans.legacy_names`;
- the sections `required_sections[<state>]` lists are present;
- the open-questions section has no open item left;
- with a constitution configured, the checklist section answers every
  constitution item that applies to the plan (global globs, plus the
  `{component}` globs of the component named in the plan's path) with one
  of the allowed verdicts, and every exception
  (the last verdict in the list) names the plan decision that justifies it.

Reference: docs/artifacts/plan.md.
"""

import re
from pathlib import Path

from .config import Config, expand_components
from .markdown import has_section, section
from .stories import Story, is_legacy, state_name

_OPEN_ITEM = re.compile(r"^\s*(?:[-*]|\d+\.)\s+\S", re.MULTILINE)
_DECISION_REFERENCE = re.compile(r"\bD-?\d+\b")


def check_plans(config: Config, stories: list[Story]) -> list[str]:
    errors = []
    for story in stories:
        rule_set = _state_name(config, story)
        if rule_set is None:
            continue
        for plan_path in _plan_paths(config, story):
            if rule_set == "in_progress" and _misnamed(config, story, plan_path):
                errors.append(
                    f"{plan_path}: a plan is named after its story — rename it to {story.path.name} "
                    f"in its component's directory, and update the story's {config.stories.plan_key!r}"
                )
            if plan_path.is_file():
                text = plan_path.read_text(encoding="utf-8")
                constitution = constitution_items(config, plan_component(config, plan_path))
                errors.extend(f"{plan_path}: {problem}" for problem in _plan_problems(config, text, rule_set, constitution))
    return errors


def _misnamed(config: Config, story: Story, plan_path: Path) -> bool:
    plans = config.plans
    relative = plan_path.relative_to(config.project_root).as_posix()
    return plans.named_after_story and relative not in plans.legacy_names and plan_path.name != story.path.name


def plan_component(config: Config, plan_path: Path) -> str | None:
    """The component a plan is for: the first component named in its path."""
    parts = set(plan_path.relative_to(config.project_root).with_suffix("").parts)
    return next((component for component in config.components if component in parts), None)


def constitution_items(config: Config, component: str | None = None) -> list[str]:
    """Rules a plan must answer: the global ones, plus its component's.

    A `{component}` glob expands to the plan's component only; for a plan
    whose component can't be told from its path, to every component.
    """
    components = (component,) if component else config.components
    items: set[str] = set()
    for pattern in expand_components(config.plans.constitution_globs, components):
        items.update(path.stem for path in config.project_root.glob(pattern) if path.is_file() and path.name != "index.md")
    return sorted(items)


def _state_name(config: Config, story: Story) -> str | None:
    """Which set of plan rules applies: `in_progress` from the moment the
    tech-lead hands the story over as planned, `implemented` once closed."""
    name = state_name(config, story)
    if name in ("planned", "in_progress"):
        return "in_progress"
    if (
        name in ("implemented", "verified")
        and not is_legacy(config, story)
        and (story.get(config.stories.date_key) or "") >= config.plans.rules_since
    ):
        return "implemented"
    return None


def _plan_paths(config: Config, story: Story) -> list[Path]:
    raw = story.get(config.stories.plan_key) or ""
    return [
        config.project_root / path
        for path in raw.split(config.stories.path_separator)
        if path and path not in config.plans.legacy
    ]


def _plan_problems(config: Config, text: str, state_name: str, constitution: list[str]) -> list[str]:
    plans = config.plans
    problems = [
        f"missing section {name!r}, required while the story is {state_name.replace('_', ' ')}"
        for name in plans.required_sections.get(state_name, ())
        if not has_section(text, name)
    ]
    open_questions = section(text, plans.open_questions_section)
    if open_questions is not None and _OPEN_ITEM.search(open_questions):
        problems.append(f"{plans.open_questions_section!r} still has open items; close them in the technical grill")
    if constitution:
        problems.extend(_constitution_problems(config, text, constitution))
    return problems


def _constitution_problems(config: Config, text: str, constitution: list[str]) -> list[str]:
    plans = config.plans
    checklist = section(text, plans.constitution_section)
    if checklist is None:
        return [f"missing section {plans.constitution_section!r}"]
    problems = []
    for item in constitution:
        line = re.search(rf"^\s*[-*]\s+`?{re.escape(item)}`?\s*:\s*(?P<verdict>.+)$", checklist, re.MULTILINE)
        if line is None:
            problems.append(f"{plans.constitution_section!r} does not answer {item!r}")
            continue
        verdict = line.group("verdict").strip()
        if not verdict.lower().startswith(tuple(plans.constitution_verdicts)):
            problems.append(f"{item!r}: verdict {verdict!r} is not one of {list(plans.constitution_verdicts)}")
        elif verdict.lower().startswith(plans.constitution_verdicts[-1]) and not _DECISION_REFERENCE.search(verdict):
            problems.append(f"{item!r}: an exception must name the decision that justifies it (D-n)")
    return problems
