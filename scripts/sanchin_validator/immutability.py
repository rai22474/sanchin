"""An implemented story, and its plans, are never edited.

The baseline is the first commit where the story's state line reads
implemented — the close commit, which also carries the plans' Review and
Retro. Any later difference in the story or its plans, committed or not, is
an edit of a closed record — except a diff that only changes link targets:
with every markdown link's target emptied on both sides, the texts are equal.
Moving a document elsewhere in the docs then doesn't leave a broken link
in a closed record; the link validator still checks the new target. A
change of behaviour is a new story that
supersedes it ([process/product.md](../../docs/process/product.md#13-stories-from-a-narrative)).

Only for stories closed under the rules (dated on or after `rules_since`,
not in `stories.legacy`): a project adopting sanchin edits the metadata of
its older stories, and that is not an edit of a record closed under these
rules. Skipped without git, and for a story whose
implemented state isn't committed yet or whose baseline commit isn't in
the history (a shallow clone).
Reference: docs/artifacts/story.md.
"""

import re
import subprocess
from pathlib import Path

from .config import Config
from .stories import Story, implemented_under_rules

_BRE_SPECIAL = re.compile(r"([.\[\]\\*^$])")
_LINK_TARGET = re.compile(r"\]\([^)]*\)")


def immutability_problems(config: Config, stories: list[Story]) -> list[str]:
    if _git(config, "rev-parse", "--is-inside-work-tree") is None:
        return []
    keys = config.stories
    pattern = f"^{_bre(keys.state_key)}:[[:space:]]*{_bre(keys.states['implemented'])}"
    problems = []
    for story in stories:
        if not implemented_under_rules(config, story):
            continue
        story_path = story.path.relative_to(config.project_root).as_posix()
        log = _git(config, "log", "--reverse", "--format=%H", "-G", pattern, "--", story_path)
        if not log:
            continue
        baseline = log.split()[0]
        paths = [story_path, *_plan_paths(config, story)]
        edited = _edited_paths(config, baseline, paths)
        if edited:
            problems.append(
                f"{story.path}: edited after it was implemented in {baseline[:8]} "
                f"({', '.join(edited)}); a change of behaviour is a new story that supersedes it"
            )
    return problems


def _edited_paths(config: Config, baseline: str, paths: list[str]) -> list[str]:
    changed = _git(config, "diff", "--name-only", baseline, "--", *paths) or ""
    return [path for path in changed.split() if not _only_link_targets_changed(config, baseline, path)]


def _only_link_targets_changed(config: Config, baseline: str, path: str) -> bool:
    before = _git_raw(config, "show", f"{baseline}:{path}")
    current = config.project_root / path
    if before is None or not current.is_file():
        return False
    after = current.read_text(encoding="utf-8")
    return _without_link_targets(_without_verification(config, before)) == _without_link_targets(_without_verification(config, after))


def _without_link_targets(text: str) -> str:
    return _LINK_TARGET.sub("]()", text)


def _without_verification(config: Config, text: str) -> str:
    """Proving a story in production edits its state and adds a date: not a change of behaviour."""
    if not config.stories.verification:
        return text
    keys = config.stories
    return re.sub(rf"^({re.escape(keys.state_key)}|{re.escape(keys.verified_key)})[ \t]*:.*\n?", "", text, count=2, flags=re.MULTILINE)


def _plan_paths(config: Config, story: Story) -> list[str]:
    raw = story.get(config.stories.plan_key) or ""
    return [path for path in raw.split(config.stories.path_separator) if path and path not in config.plans.legacy]


def _bre(text: str) -> str:
    return _BRE_SPECIAL.sub(r"\\\1", text)


def _git(config: Config, *arguments: str) -> str | None:
    output = _git_raw(config, *arguments)
    return output.strip() if output is not None else None


def _git_raw(config: Config, *arguments: str) -> str | None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(config.project_root), *arguments],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return completed.stdout if completed.returncode == 0 else None
