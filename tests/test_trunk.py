"""`main` holds every story's state: `state`, `set-state`, `sync` and the session hook."""

import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from fixture import ADAPTER, Project, story

from sanchin_validator.cli import main

GIT_IDENTITY = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t",
}


class TrunkTest(unittest.TestCase):
    def setUp(self):
        identity = mock.patch.dict("os.environ", GIT_IDENTITY)
        identity.start()
        self.addCleanup(identity.stop)
        self.project = Project()
        self.addCleanup(self.project.close)
        self.project.write("docs/index.md", "# Docs\n")
        self.project.write("docs/stories/story-1.md", story("ST-1", "planned"))
        self.project.write("docs/stories/story-2.md", story("ST-2", "pending"))
        self.git(self.project.root, "init", "-q", "-b", "main")
        self.git(self.project.root, "add", "-A")
        self.git(self.project.root, "commit", "-q", "-m", "start")
        self._worktrees = tempfile.TemporaryDirectory()
        self.addCleanup(self._worktrees.cleanup)
        self.worktree = Path(self._worktrees.name) / "story"
        self.git(self.project.root, "worktree", "add", "-q", "-b", "story", str(self.worktree))

    def git(self, root, *arguments):
        return subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True, text=True).stdout

    def run_cli(self, root, *arguments):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--project", str(root), *arguments])
        return code, out.getvalue() + err.getvalue()

    def state_on_main(self, path="docs/stories/story-1.md"):
        return self.git(self.project.root, "show", f"main:{path}").split("\n")[2]

    def commit_on_main(self, relative, content, message="main moves"):
        self.project.write(relative, content)
        self.git(self.project.root, "commit", "-q", "-am", message)

    def add_on_main(self, relative, content):
        self.project.write(relative, content)
        self.git(self.project.root, "add", relative)
        self.git(self.project.root, "commit", "-q", "-m", f"add {relative}")

    # --- state ---------------------------------------------------------------

    def test_state_reads_main_and_shows_where_the_checkout_differs(self):
        self.commit_on_main("docs/stories/story-1.md", story("ST-1", "in progress"))
        code, output = self.run_cli(self.worktree, "state", "ST-1")
        self.assertEqual(code, 0)
        self.assertIn("ST-1\tin progress\tdocs/stories/story-1.md\t(this checkout: planned)", output)

    def test_state_filters_by_state(self):
        code, output = self.run_cli(self.worktree, "state", "--state", "pending")
        self.assertEqual(code, 0)
        self.assertIn("ST-2", output)
        self.assertNotIn("ST-1", output)

    # --- set-state -------------------------------------------------------------

    def test_claim_from_a_worktree_commits_on_main_and_syncs_the_worktree(self):
        code, output = self.run_cli(self.worktree, "set-state", "ST-1", "in_progress")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.state_on_main(), "state: in progress")
        self.assertEqual(self.git(self.project.root, "log", "-1", "--format=%s"), "ST-1: in progress\n")
        self.assertIn("state: in progress", (self.worktree / "docs/stories/story-1.md").read_text())
        self.assertEqual(self.git(self.project.root, "status", "--porcelain"), "")

    def test_a_story_already_claimed_cant_be_claimed_again(self):
        self.commit_on_main("docs/stories/story-1.md", story("ST-1", "in progress"))
        code, output = self.run_cli(self.worktree, "set-state", "ST-1", "in progress")
        self.assertEqual(code, 1)
        self.assertIn("already in progress on main", output)

    def test_only_the_process_moves_are_allowed(self):
        code, output = self.run_cli(self.worktree, "set-state", "ST-2", "planned")
        self.assertEqual(code, 1)
        self.assertIn("may move to: ready", output)
        code, _ = self.run_cli(self.worktree, "set-state", "ST-1", "implemented")
        self.assertEqual(code, 1)

    def test_a_story_with_uncommitted_changes_on_main_is_left_alone(self):
        self.project.write("docs/stories/story-1.md", story("ST-1", "planned", body="draft\n"))
        code, output = self.run_cli(self.worktree, "set-state", "ST-1", "in_progress")
        self.assertEqual(code, 1)
        self.assertIn("uncommitted changes", output)
        self.assertEqual(self.state_on_main(), "state: planned")

    def test_a_story_this_branch_changes_must_be_published_first(self):
        (self.worktree / "docs/stories/story-2.md").write_text(story("ST-2", "pending", body="more\n"))
        self.git(self.worktree, "commit", "-q", "-am", "refine")
        code, output = self.run_cli(self.worktree, "set-state", "ST-2", "ready")
        self.assertEqual(code, 1)
        self.assertIn("sync --publish", output)

    def test_derived_files_are_regenerated_in_the_same_commit(self):
        self.commit_on_main(".claude/sanchin.yaml", ADAPTER + "generate:\n  - grep '^state:' docs/stories/*.md > docs/states.txt\n")
        self.project.write("docs/notes.md", "uncommitted, not mine\n")
        code, output = self.run_cli(self.worktree, "set-state", "ST-2", "ready")
        self.assertEqual(code, 0, output)
        committed = self.git(self.project.root, "show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(committed, ["docs/states.txt", "docs/stories/story-2.md"])
        self.assertIn("story-2.md:state: ready", self.git(self.project.root, "show", "main:docs/states.txt"))

    def test_the_catalog_row_moves_with_the_story_in_the_same_commit(self):
        catalog = (
            "# Stories\n\n| Story | Kind | State |\n|---|---|---|\n"
            "| [ST-1](story-1.md) — One | technical | ready |\n"
            "| [ST-2](story-2.md) — Two | functional | pending |\n"
        )
        self.add_on_main("docs/stories/index.md", catalog)
        code, output = self.run_cli(self.worktree, "set-state", "ST-1", "in_progress")
        self.assertEqual(code, 0, output)
        committed = self.git(self.project.root, "show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(committed, ["docs/stories/index.md", "docs/stories/story-1.md"])
        on_main = self.git(self.project.root, "show", "main:docs/stories/index.md")
        in_progress = self.state_on_main().removeprefix("state: ")
        self.assertIn(f"| [ST-1](story-1.md) — One | technical | {in_progress} |\n", on_main)
        self.assertIn("| [ST-2](story-2.md) — Two | functional | pending |\n", on_main)

    def test_a_catalog_without_the_storys_row_is_left_alone(self):
        self.add_on_main("docs/stories/index.md", "# Stories\n\n| Story | State |\n|---|---|\n| [ST-2](story-2.md) | pending |\n")
        code, output = self.run_cli(self.worktree, "set-state", "ST-1", "in_progress")
        self.assertEqual(code, 0, output)
        committed = self.git(self.project.root, "show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(committed, ["docs/stories/story-1.md"])

    def test_a_claim_is_pushed_when_asked(self):
        remote = Path(self._worktrees.name) / "remote.git"
        self.git(self.project.root, "init", "-q", "--bare", str(remote))
        self.git(self.project.root, "remote", "add", "origin", str(remote))
        self.git(self.project.root, "push", "-q", "origin", "main")
        code, output = self.run_cli(self.worktree, "set-state", "ST-1", "in_progress", "--push")
        self.assertEqual(code, 0, output)
        self.assertIn("state: in progress", self.git(remote, "show", "main:docs/stories/story-1.md"))

    # --- claim / release ------------------------------------------------------------

    def test_claim_records_the_branch_on_main_and_blocks_another_holder(self):
        code, output = self.run_cli(self.worktree, "claim", "ST-2")
        self.assertEqual(code, 0, output)
        self.assertIn("holder: story", self.git(self.project.root, "show", "main:docs/stories/story-2.md"))
        self.assertIn("holder: story", (self.worktree / "docs/stories/story-2.md").read_text())
        code, output = self.run_cli(self.worktree, "state", "ST-2")
        self.assertIn("(held by story)", output)
        code, output = self.run_cli(self.worktree, "claim", "ST-2", "--as", "other")
        self.assertEqual(code, 1)
        self.assertIn("held by story", output)
        code, output = self.run_cli(self.worktree, "set-state", "ST-2", "ready", "--as", "other")
        self.assertEqual(code, 1)
        self.assertIn("only its holder moves it", output)

    def test_the_holders_move_releases_the_story(self):
        self.run_cli(self.worktree, "claim", "ST-2")
        code, output = self.run_cli(self.worktree, "set-state", "ST-2", "ready")
        self.assertEqual(code, 0, output)
        on_main = self.git(self.project.root, "show", "main:docs/stories/story-2.md")
        self.assertIn("state: ready", on_main)
        self.assertNotIn("holder:", on_main)

    def test_claim_needs_a_named_holder_and_a_claimable_state(self):
        code, output = self.run_cli(self.project.root, "claim", "ST-2")
        self.assertEqual(code, 1)
        self.assertIn("--as", output)
        code, output = self.run_cli(self.worktree, "claim", "ST-1")
        self.assertEqual(code, 1)
        self.assertIn("only a story that is pending, ready", output)

    def test_release_is_the_holders_unless_forced(self):
        self.run_cli(self.worktree, "claim", "ST-2")
        code, output = self.run_cli(self.project.root, "release", "ST-2")
        self.assertEqual(code, 1)
        self.assertIn("--force", output)
        code, output = self.run_cli(self.project.root, "release", "ST-2", "--force")
        self.assertEqual(code, 0, output)
        self.assertNotIn("holder:", self.git(self.project.root, "show", "main:docs/stories/story-2.md"))

    # --- sync --------------------------------------------------------------------

    def test_sync_rebases_the_branch_onto_main(self):
        (self.worktree / "app.py").write_text("x = 1\n")
        self.git(self.worktree, "add", "app.py")
        self.git(self.worktree, "commit", "-q", "-m", "work")
        self.commit_on_main("docs/stories/story-2.md", story("ST-2", "ready"))
        code, output = self.run_cli(self.worktree, "sync")
        self.assertEqual(code, 0, output)
        self.assertIn("rebased story onto main", output)
        self.assertIn("state: ready", (self.worktree / "docs/stories/story-2.md").read_text())
        self.assertEqual(self.git(self.worktree, "rev-list", "--count", "HEAD..main"), "0\n")

    def test_sync_leaves_a_dirty_or_conflicting_branch_as_it_is(self):
        self.commit_on_main("docs/stories/story-2.md", story("ST-2", "ready"))
        (self.worktree / "docs/stories/story-1.md").write_text("edited\n")
        code, output = self.run_cli(self.worktree, "sync")
        self.assertEqual(code, 1)
        self.assertIn("uncommitted changes", output)
        self.git(self.worktree, "commit", "-q", "-am", "clash")
        self.commit_on_main("docs/stories/story-1.md", story("ST-1", "ready"))
        code, output = self.run_cli(self.worktree, "sync")
        self.assertEqual(code, 1)
        self.assertIn("doesn't rebase cleanly", output)
        self.assertEqual(self.git(self.worktree, "status", "--porcelain"), "")

    def test_verified_comes_after_implemented_and_stamps_its_day(self):
        self.commit_on_main("docs/stories/story-1.md", story("ST-1", "implemented", "date: 2026-12-01\n"))
        code, output = self.run_cli(self.project.root, "set-state", "ST-1", "verified")
        self.assertEqual(code, 1)
        self.assertIn("no `verified` in stories.states", output)
        self.project.write(".claude/sanchin.yaml", ADAPTER.replace("  rules_since:", "  states: {verified: verified}\n  rules_since:"))
        self.git(self.project.root, "commit", "-q", "-am", "adapter")
        code, output = self.run_cli(self.project.root, "set-state", "ST-1", "verified")
        self.assertEqual(code, 0, output)
        text = self.git(self.project.root, "show", "main:docs/stories/story-1.md")
        self.assertRegex(text, r"state: verified\nverified: \d{4}-\d\d-\d\d\n")

    def test_publish_fast_forwards_main_to_an_artifacts_only_branch(self):
        (self.worktree / "docs/stories/story-2.md").write_text(story("ST-2", "ready"))
        self.git(self.worktree, "commit", "-q", "-am", "refine ST-2")
        code, output = self.run_cli(self.worktree, "sync", "--publish")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.state_on_main("docs/stories/story-2.md"), "state: ready")
        self.assertIn("state: ready", (self.project.root / "docs/stories/story-2.md").read_text())

    def test_publish_refuses_a_branch_with_code(self):
        (self.worktree / "app.py").write_text("x = 1\n")
        self.git(self.worktree, "add", "app.py")
        self.git(self.worktree, "commit", "-q", "-m", "code")
        code, output = self.run_cli(self.worktree, "sync", "--publish")
        self.assertEqual(code, 1)
        self.assertIn("more than artifacts (app.py)", output)

    # --- session hook ---------------------------------------------------------------

    def session_hook(self, cwd):
        payload = json.dumps({"cwd": str(cwd), "hook_event_name": "SessionStart"})
        out = io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(payload)), redirect_stdout(out):
            main(["--project", str(cwd), "session-hook"])
        return out.getvalue()

    def test_session_hook_rebases_a_worktree_behind_main(self):
        self.commit_on_main("docs/stories/story-2.md", story("ST-2", "ready"))
        output = json.loads(self.session_hook(self.worktree))
        self.assertIn("rebased story onto main", output["systemMessage"])
        self.assertIn("scripts/sanchin state", output["hookSpecificOutput"]["additionalContext"])
        self.assertIn("state: ready", (self.worktree / "docs/stories/story-2.md").read_text())

    def test_session_hook_is_silent_on_main_and_when_up_to_date(self):
        self.assertEqual(self.session_hook(self.project.root), "")
        self.assertEqual(self.session_hook(self.worktree), "")

    def test_session_hook_only_warns_or_stays_off_as_the_adapter_says(self):
        for mode in ("warn", "off"):
            (self.worktree / ".claude/sanchin.yaml").write_text(ADAPTER + f"session:\n  sync_on_start: {mode}\n")
            self.git(self.worktree, "commit", "-q", "-am", mode)
            self.commit_on_main("docs/stories/story-2.md", story("ST-2", "ready" if mode == "warn" else "pending"))
            output = self.session_hook(self.worktree)
            self.assertEqual(self.git(self.worktree, "rev-list", "--count", "HEAD..main"), "1\n")
            if mode == "warn":
                self.assertIn("1 commit(s) behind the local main", json.loads(output)["systemMessage"])
            else:
                self.assertEqual(output, "")
            self.git(self.worktree, "reset", "-q", "--hard", "main")


if __name__ == "__main__":
    unittest.main()
