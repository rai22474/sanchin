"""`main` holds every story's state; story worktrees follow it.

- `state`: each story's state as the local `main` has it committed, whatever
  the current worktree's checkout says (a difference is shown);
- `set-state`: one state change, committed on `main` in the checkout that
  has it, derived files regenerated in the same commit, then the current
  worktree rebased onto it. Only the moves of docs/process/states.md are
  allowed, so a story already claimed can't be claimed twice. A move
  releases the story's holder, and only the holder may make it;
- `claim` / `release`: record on `main` which branch refines or plans a
  pending or ready story (its `holder` field), or remove it;
- `sync`: rebase the current worktree's branch onto the local `main`;
  `--publish` also fast-forwards `main` to the branch when the branch
  carries only artifacts (docs and feature files).

Reference: docs/process/working-rules.md#main-holds-the-state.
"""

import datetime
import hashlib
import re
import subprocess
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path

from .config import Config, load_config
from .markdown import parse_frontmatter
from .roadmap import write_blocks
from .stories import Story, load_stories, state_name

TRUNK = "main"

# The moves a state change may make: forward one step, or back to the role
# that owes the answer (docs/process/states.md). Implemented is set by the
# close commit on the story's branch, never here.
TRANSITIONS = {
    "pending": ("ready",),
    "ready": ("planned", "pending"),
    "planned": ("in_progress", "ready"),
    "in_progress": ("ready",),
    "implemented": ("verified",),
}
# The states a refining or planning session claims a story in: the product
# owner refines a pending one, the tech-lead plans a ready one. Delivery
# claims by moving the story to in progress.
CLAIMABLE = ("pending", "ready")


class TrunkError(Exception):
    pass


@dataclass(frozen=True)
class SyncResult:
    status: str  # trunk, detached, up-to-date, rebased, dirty, pushed-branch, conflict, published, refused
    message: str


def git(root: Path, *arguments: str, check: bool = True) -> subprocess.CompletedProcess:
    completed = subprocess.run(
        ["git", "-C", str(root), "-c", "core.quotepath=off", *arguments],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if check and completed.returncode != 0:
        raise TrunkError(f"git {' '.join(arguments)} failed: {(completed.stderr or completed.stdout).strip()}")
    return completed


def trunk_checkout(root: Path) -> Path | None:
    """The working tree (main checkout or linked worktree) that has `main` checked out."""
    listing = git(root, "worktree", "list", "--porcelain", check=False)
    if listing.returncode != 0:
        return None
    current = None
    for line in listing.stdout.splitlines():
        if line.startswith("worktree "):
            current = Path(line[len("worktree "):]).resolve()
        elif line == f"branch refs/heads/{TRUNK}" and current is not None:
            return current
    return None


def stories_on_trunk(config: Config) -> list[Story]:
    """The stories as `main` has them committed, at their paths in `config`'s project."""
    root = config.project_root
    directory = config.stories.directory.resolve().relative_to(root.resolve()).as_posix()
    pattern = config.stories.glob
    recursive = "/" in pattern
    listed = git(root, "ls-tree", "--name-only", *(["-r"] if recursive else []), TRUNK, "--", f"{directory}/", check=False)
    if listed.returncode != 0:
        raise TrunkError(f"can't read {directory} on {TRUNK}: {listed.stderr.strip()}")
    stories = []
    for path in sorted(listed.stdout.splitlines()):
        name = path[len(directory) + 1 :]
        if not fnmatch(name, pattern):
            continue
        text = git(root, "show", f"{TRUNK}:{path}").stdout
        fields, _ = parse_frontmatter(text)
        if fields is not None:
            stories.append(Story(root / path, text, fields))
    return stories


def state_rows(config: Config, wanted_ids: list[str], wanted_state: str | None) -> list[str]:
    """One line per story: id, state on `main`, path; who holds it, and this checkout's state when it differs."""
    here = {story.get(config.stories.id_key): story.get(config.stories.state_key) for story in load_stories(config)[0]}
    wanted_value = _state_value(config, wanted_state) if wanted_state else None
    rows = []
    for story in stories_on_trunk(config):
        story_id, value = story.get(config.stories.id_key), story.get(config.stories.state_key)
        if wanted_ids and story_id not in wanted_ids:
            continue
        if wanted_value and value != wanted_value:
            continue
        row = f"{story_id}\t{value}\t{story.path.relative_to(config.project_root).as_posix()}"
        holder = story.get(config.stories.holder_key)
        if holder:
            row += f"\t(held by {holder})"
        if story_id in here and here[story_id] != value:
            row += f"\t(this checkout: {here[story_id]})"
        rows.append(row)
    return rows


def set_state(config: Config, story_id: str, target: str, push: bool = False, message: str | None = None, as_name: str | None = None) -> list[str]:
    """Commit one state change on `main`, releasing the story's holder; returns what was done, line by line."""
    trunk_root, trunk_config, story = _story_on_trunk(config, story_id)
    keys = trunk_config.stories
    current, wanted = state_name(trunk_config, story), _state_name(trunk_config, target)
    old_value, new_value = story.get(keys.state_key) or "", keys.states[wanted]
    if current == wanted:
        raise TrunkError(f"{story_id} is already {old_value} on {TRUNK}: someone else holds it, or the change is done")
    if wanted == "verified" and not keys.verification:
        raise TrunkError("this project's adapter has no `verified` in stories.states: a story is done once implemented")
    if wanted not in TRANSITIONS.get(current or "", ()):
        allowed = ", ".join(keys.states[name] for name in TRANSITIONS.get(current or "", ())) or "none"
        raise TrunkError(f"{story_id} is {old_value} on {TRUNK}; it may move to: {allowed}")
    holder = story.get(keys.holder_key)
    if holder and holder != (as_name or _holder_name(config, required=False)):
        raise TrunkError(f"{story_id} is held by {holder}; only its holder moves it (or `sanchin release {story_id} --force`)")
    text = _with_state(story.text, keys.state_key, old_value, new_value)
    text = _without_field(text, keys.holder_key)
    if wanted == "verified":
        text = _with_field_after(text, keys.state_key, keys.verified_key, datetime.date.today().isoformat())
    return _commit_on_trunk(config, trunk_root, trunk_config, story, text, message or f"{story_id}: {new_value}",
                            f"{story_id}: {old_value} -> {new_value}", push,
                            also=_catalog_row(trunk_root, trunk_config, story, new_value))


def claim(config: Config, story_id: str, push: bool = False, as_name: str | None = None) -> list[str]:
    """Record on `main` who refines or plans a story, so no other session takes it meanwhile."""
    trunk_root, trunk_config, story = _story_on_trunk(config, story_id)
    keys = trunk_config.stories
    current = state_name(trunk_config, story)
    if current not in CLAIMABLE:
        allowed = ", ".join(keys.states[name] for name in CLAIMABLE)
        raise TrunkError(f"{story_id} is {story.get(keys.state_key)} on {TRUNK}; only a story that is {allowed} is claimed this way")
    name = as_name or _holder_name(config, required=True)
    holder = story.get(keys.holder_key)
    if holder == name:
        return [f"{story_id} is already held by {name}"]
    if holder:
        raise TrunkError(f"{story_id} is held by {holder}; it is someone else's until they hand it over or release it")
    text = _with_field_after(story.text, keys.state_key, keys.holder_key, name)
    return _commit_on_trunk(config, trunk_root, trunk_config, story, text, f"{story_id}: held by {name}",
                            f"{story_id}: held by {name}", push)


def release(config: Config, story_id: str, force: bool = False, push: bool = False, as_name: str | None = None) -> list[str]:
    """Remove a story's holder on `main` without moving its state."""
    trunk_root, trunk_config, story = _story_on_trunk(config, story_id)
    keys = trunk_config.stories
    holder = story.get(keys.holder_key)
    if not holder:
        return [f"{story_id} has no holder"]
    if not force and holder != (as_name or _holder_name(config, required=False)):
        raise TrunkError(f"{story_id} is held by {holder}; pass --force to release someone else's claim")
    text = _without_field(story.text, keys.holder_key)
    return _commit_on_trunk(config, trunk_root, trunk_config, story, text, f"{story_id}: released by {holder}",
                            f"{story_id}: released ({holder})", push)


def _story_on_trunk(config: Config, story_id: str) -> tuple[Path, Config, Story]:
    trunk_root = trunk_checkout(config.project_root)
    if trunk_root is None:
        raise TrunkError(f"no checkout has {TRUNK} checked out; check it out in the main working tree")
    trunk_config = load_config(trunk_root)
    story = next((s for s in stories_on_trunk(trunk_config) if s.get(trunk_config.stories.id_key) == story_id), None)
    if story is None:
        raise TrunkError(f"{story_id}: no such story on {TRUNK}")
    return trunk_root, trunk_config, story


def _holder_name(config: Config, required: bool) -> str | None:
    """Who claims: the current worktree's branch. The `main` checkout names no one."""
    branch = git(config.project_root, "symbolic-ref", "--short", "-q", "HEAD", check=False).stdout.strip()
    if branch and branch != TRUNK:
        return branch
    if required:
        raise TrunkError(f"claim from the worktree branch you work in, or name the holder with --as")
    return None


def _commit_on_trunk(config: Config, trunk_root: Path, trunk_config: Config, story: Story, text: str,
                     message: str, summary: str, push: bool, also: dict[str, str] | None = None) -> list[str]:
    """`also`: other files of the same change, by path relative to the `main` checkout, with their new text."""
    relative = story.path.relative_to(trunk_root).as_posix()
    also = also or {}
    for path in (relative, *also):
        if git(trunk_root, "status", "--porcelain", "--", path).stdout.strip():
            raise TrunkError(f"{path} has uncommitted changes in the {TRUNK} checkout ({trunk_root}); commit or discard them first")
    here = config.project_root.resolve()
    if here != trunk_root and git(here, "diff", "--name-only", f"{TRUNK}...HEAD", "--", relative).stdout.strip():
        raise TrunkError(f"this branch changes {relative}; publish it to {TRUNK} first (`sanchin sync --publish`)")

    before = _dirty(trunk_root)
    story.path.write_text(text, encoding="utf-8")
    for path, content in also.items():
        (trunk_root / path).write_text(content, encoding="utf-8")
    _regenerate(trunk_config)
    after = _dirty(trunk_root)
    clobbered = sorted(path for path, digest in before.items() if after.get(path) != digest)
    if clobbered:
        raise TrunkError(
            f"regenerating changed files that already had uncommitted changes in the {TRUNK} checkout: "
            f"{', '.join(clobbered)}; {relative} is edited but nothing was committed"
        )
    paths = sorted({relative, *also} | {path for path in after if path not in before})
    git(trunk_root, "add", "--", *paths)
    git(trunk_root, "commit", "-q", "-m", message, "--", *paths)
    done = [f"{summary}, committed on {TRUNK} ({', '.join(paths)})"]
    if push:
        pushed = git(trunk_root, "push", "-q", "origin", TRUNK, check=False)
        if pushed.returncode != 0:
            raise TrunkError(f"committed on the local {TRUNK} but the push failed: {pushed.stderr.strip()}")
        done.append(f"pushed {TRUNK}")
    if here != trunk_root:
        done.append(sync(config).message)
    return done


def sync(config: Config, publish: bool = False) -> SyncResult:
    """Rebase the current branch onto the local `main`; with `publish`, then fast-forward `main` to it."""
    root = config.project_root.resolve()
    trunk_root = trunk_checkout(root)
    if trunk_root is None or trunk_root == root:
        return SyncResult("trunk", f"this checkout is {TRUNK}; nothing to sync")
    branch = git(root, "symbolic-ref", "--short", "-q", "HEAD", check=False).stdout.strip()
    if not branch:
        return SyncResult("detached", f"HEAD is detached; not synced with {TRUNK}")
    behind = int(git(root, "rev-list", "--count", f"HEAD..{TRUNK}").stdout.strip() or 0)
    if behind:
        result = _rebase(root, branch, behind)
        if result.status != "rebased":
            return result
    else:
        result = SyncResult("up-to-date", f"{branch} is up to date with {TRUNK}")
    if not publish:
        return result
    return _publish(config, root, trunk_root, branch, result)


def behind_trunk(root: Path) -> int:
    trunk_root = trunk_checkout(root)
    if trunk_root is None or trunk_root == root.resolve():
        return 0
    counted = git(root, "rev-list", "--count", f"HEAD..{TRUNK}", check=False)
    return int(counted.stdout.strip() or 0) if counted.returncode == 0 else 0


def _rebase(root: Path, branch: str, behind: int) -> SyncResult:
    if git(root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}", check=False).returncode == 0:
        return SyncResult(
            "pushed-branch",
            f"{branch} is {behind} commit(s) behind {TRUNK} but is pushed; rebasing would rewrite it — do it yourself if you mean to",
        )
    if git(root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        return SyncResult("dirty", f"{branch} is {behind} commit(s) behind {TRUNK} and has uncommitted changes; commit them, then `sanchin sync`")
    rebased = git(root, "rebase", "-q", TRUNK, check=False)
    if rebased.returncode != 0:
        git(root, "rebase", "--abort", check=False)
        return SyncResult("conflict", f"{branch} is {behind} commit(s) behind {TRUNK} and doesn't rebase cleanly; rebase it by hand")
    return SyncResult("rebased", f"rebased {branch} onto {TRUNK} ({behind} new commit(s) from {TRUNK})")


def _publish(config: Config, root: Path, trunk_root: Path, branch: str, synced: SyncResult) -> SyncResult:
    changed = git(root, "diff", "--name-only", f"{TRUNK}...HEAD").stdout.splitlines()
    if not changed:
        return SyncResult(synced.status, synced.message + f"; nothing to publish")
    code = [path for path in changed if not _is_artifact(config, path)]
    if code:
        return SyncResult("refused", f"{branch} changes more than artifacts ({', '.join(code[:5])}); it reaches {TRUNK} through the merge, not a publish")
    merged = git(trunk_root, "merge", "-q", "--ff-only", branch, check=False)
    if merged.returncode != 0:
        return SyncResult("refused", f"couldn't fast-forward {TRUNK} to {branch}: {(merged.stderr or merged.stdout).strip()}")
    return SyncResult("published", f"{synced.message}; fast-forwarded {TRUNK} to {branch} ({len(changed)} file(s))")


def _is_artifact(config: Config, path: str) -> bool:
    docs = config.docs.root.resolve().relative_to(config.project_root.resolve()).as_posix()
    if path == docs or path.startswith(f"{docs}/"):
        return True
    return any(fnmatch(path, pattern) or fnmatch(path, pattern.replace("**/", "")) for pattern in config.scenarios.globs)


def _state_name(config: Config, target: str) -> str:
    states = config.stories.states
    if target in states:
        return target
    for name, value in states.items():
        if value == target:
            return name
    raise TrunkError(f"unknown state {target!r}; one of: {', '.join(states.values())}")


def _state_value(config: Config, target: str) -> str:
    return config.stories.states[_state_name(config, target)]


def _with_state(text: str, key: str, old: str, new: str) -> str:
    end = text.find("\n---", 3)
    pattern = re.compile(rf"^({re.escape(key)}\s*:\s*){re.escape(old)}", re.MULTILINE)
    frontmatter, replaced = pattern.subn(lambda match: match.group(1) + new, text[:end], count=1)
    if not replaced:
        raise TrunkError(f"can't find the line `{key}: {old}` in the frontmatter")
    return frontmatter + text[end:]


def _catalog_row(trunk_root: Path, config: Config, story: Story, new: str) -> dict[str, str]:
    """
    The stories catalog's row for the story with its state cell set to `new`, so a hand-written
    catalog doesn't fall behind the story. Only a row that links to the story's file and has exactly
    one cell holding a state value is touched, whatever state it showed; anything else is left as it is.
    """
    index = config.stories.directory / "index.md"
    if not index.is_file():
        return {}
    states = set(config.stories.states.values())
    link = f"]({story.path.name})"
    lines = index.read_text(encoding="utf-8").split("\n")
    rows = [number for number, line in enumerate(lines) if line.lstrip().startswith("|") and link in line]
    if len(rows) != 1:
        return {}
    cells = lines[rows[0]].split("|")
    state_cells = [number for number, cell in enumerate(cells) if cell.strip() in states]
    if len(state_cells) != 1:
        return {}
    cell = cells[state_cells[0]]
    cells[state_cells[0]] = cell[: len(cell) - len(cell.lstrip())] + new + cell[len(cell.rstrip()) :]
    lines[rows[0]] = "|".join(cells)
    updated = "\n".join(lines)
    if updated == index.read_text(encoding="utf-8"):
        return {}
    return {index.resolve().relative_to(trunk_root.resolve()).as_posix(): updated}


def _with_field_after(text: str, after_key: str, key: str, value: str) -> str:
    end = text.find("\n---", 3)
    pattern = re.compile(rf"^{re.escape(after_key)}\s*:.*$", re.MULTILINE)
    match = pattern.search(text, 0, end)
    if match is None:
        raise TrunkError(f"can't find the line `{after_key}:` in the frontmatter")
    return text[: match.end()] + f"\n{key}: {value}" + text[match.end() :]


def _without_field(text: str, key: str) -> str:
    end = text.find("\n---", 3)
    pattern = re.compile(rf"^{re.escape(key)}\s*:.*\n", re.MULTILINE)
    return pattern.sub("", text[: end + 1], count=1) + text[end + 1 :]


def _regenerate(config: Config) -> None:
    if config.roadmap is not None:
        problems = write_blocks(config, load_stories(config)[0])
        if problems:
            raise TrunkError("; ".join(problems))
    for command in config.generate:
        completed = subprocess.run(command, shell=True, cwd=config.project_root, capture_output=True, text=True, timeout=600, check=False)
        if completed.returncode != 0:
            raise TrunkError(f"generate command failed: {command}\n{(completed.stderr or completed.stdout).strip()}")


def _dirty(root: Path) -> dict[str, str]:
    """Every modified or untracked file in the checkout, with a digest of its content."""
    listed = git(root, "status", "--porcelain", "-z", "--untracked-files=all").stdout
    dirty = {}
    entries = iter(listed.split("\0"))
    for entry in entries:
        if not entry:
            continue
        status, path = entry[:2], entry[3:]
        if "R" in status or "C" in status:
            next(entries, None)  # the rename's source follows
        file = root / path
        dirty[path] = hashlib.sha256(file.read_bytes()).hexdigest() if file.is_file() else "deleted"
    return dirty
