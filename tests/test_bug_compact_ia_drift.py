#!/usr/bin/env python3
"""Nightly worklog-compact failed at commit on "doc metadata drift".

Compaction evicts old closed snapshots from done.jsonl into archive.jsonl.
ia.py, ia_render.py and ia_graph.py folded only todo+done, so after an
eviction every plan whose items were all archived lost them: plan_lifecycle
returned "planned" instead of "completed", `ia-normalize --check` wanted to
rewrite the sidecars, and hooks/pre-commit refused the bot's commit. The
run failed every night from Oct 17, 2026 (56 in a row). Rendered ticket and
release pages silently dropped the archived items too.

The invariant: compaction moves events between files and must never change
derived IA metadata. The end-to-end case replays the workflow's exact step
order (compact -> roadmap-render -> ia-inventory -> ia-manifest ->
pre-commit) in a throwaway repo.

Worklog item: 01M9NJ76VPRRDQHHP9TTBQ394S
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "bin", "wiki-ticket")
sys.path.insert(0, BIN)
import ia  # noqa: E402
import ia_graph  # noqa: E402
import ia_render  # noqa: E402
from compact import compact  # noqa: E402

PLAN_KEY = "plan/2026-01-05-archived-plan"
OLD = ("01AAAAAAAAAAAAAAAAAAAAAAA1", "01AAAAAAAAAAAAAAAAAAAAAAA2")
OPEN = "01AAAAAAAAAAAAAAAAAAAAAAA9"


def iso_days_ago(days):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ",
                         time.gmtime(time.time() - days * 86400))


def closed_snapshot(item, n):
    return {"ev": "01A1%022d" % n, "ts": iso_days_ago(400),
            "actor": "compactor", "item": item, "op": "snapshot",
            "through": "01A0%022d" % n,
            "set": {"level": "task", "kind": "feature", "title": item[-2:],
                    "status": "done", "resolution": "shipped",
                    "milestone": "v0.1.0"}}


def write_jsonl(path, events):
    with open(path, "w", encoding="utf-8") as fh:
        for e in events:
            fh.write(json.dumps(e) + "\n")


class SandboxRepo(unittest.TestCase):
    """A repo with one fully-closed plan whose items are old enough to be
    evicted on the next compaction, and one open item so todo is non-empty."""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="worklog-compact-ia-")
        self.addCleanup(shutil.rmtree, self.d, True)
        self.cwd = os.getcwd()
        os.chdir(self.d)
        self.addCleanup(os.chdir, self.cwd)
        for sub in (".work", "docs/plans", "docs/.index"):
            os.makedirs(sub)
        write_jsonl(".work/todo.jsonl", [{
            "ev": "01A9%022d" % 9, "ts": iso_days_ago(1), "actor": "t",
            "item": OPEN, "op": "create",
            "set": {"level": "task", "kind": "ops", "title": "open",
                    "status": "todo"}}])
        write_jsonl(".work/done.jsonl",
                    [closed_snapshot(i, n) for n, i in enumerate(OLD, 1)])
        with open("docs/plans/2026-01-05-archived-plan.md", "w") as fh:
            fh.write("---\ndate: 2026-01-05\nslug: archived-plan\n"
                     "title: Archived plan\nitems: [%s]\n---\n\n"
                     "# Archived plan\n" % ", ".join(OLD))

    def compact(self):
        compact(".work/todo.jsonl", ".work/done.jsonl", ".work/archive.jsonl")
        with open(".work/archive.jsonl", encoding="utf-8") as fh:
            archived = {json.loads(l)["item"] for l in fh if l.strip()}
        self.assertEqual(archived, set(OLD), "precondition: eviction ran")


class TestIaReadsTheArchive(SandboxRepo):
    def test_log_paths_cover_the_archive(self):
        self.assertIn(".work/archive.jsonl", ia.LOG_PATHS)

    def test_plan_stays_completed_after_its_items_are_archived(self):
        ia.normalize()
        self.assertEqual(ia.read_sidecar(PLAN_KEY)["status"], "completed")
        self.compact()
        self.assertEqual(ia.build_records()[PLAN_KEY]["status"], "completed")
        self.assertEqual(ia.normalize(check=True), [])

    def test_compaction_leaves_derived_records_unchanged(self):
        # drop_dynamic_sidecar: compare what the log derives, not what the
        # last normalize happened to write into the sidecar.
        before = ia.build_records(drop_dynamic_sidecar=True)
        self.compact()
        self.assertEqual(ia.build_records(drop_dynamic_sidecar=True), before)

    def test_rendered_pages_keep_archived_items(self):
        ia.normalize()
        ia.write_inventory()
        ia_render.write_all()
        self.compact()
        rendered, _, _, graph = ia_render.render_all()
        for iid in OLD:
            self.assertIn("tickets/%s.md" % iid, rendered)
        self.assertEqual(ia_render.write_all(check=True), [])
        self.assertEqual(ia_graph.build_graph(), graph)


def git(*args):
    subprocess.run(["git"] + list(args), check=True, capture_output=True)


class TestNightlyWorkflowStepsPassPreCommit(SandboxRepo):
    """Replays .github/workflows/compact.yml from compaction to the hook."""

    def setUp(self):
        super().setUp()
        shutil.copytree(os.path.join(ROOT, "bin"), "bin")
        shutil.copytree(os.path.join(ROOT, "hooks"), "hooks")
        git("init", "-q", "-b", "main")
        git("config", "user.email", "t@test.invalid")
        git("config", "user.name", "t")
        self.run_ok("bin/wiki-ticket/worklog", "roadmap-render")
        self.run_ok("bin/wiki-ticket/worklog", "ia-index")
        git("add", "-A")
        git("commit", "-qm", "seed", "--no-verify")

    def run_ok(self, *cmd, env=None):
        r = subprocess.run(list(cmd), capture_output=True, text=True,
                           env=dict(os.environ, **(env or {})))
        self.assertEqual(r.returncode, 0,
                         "%s failed:\n%s%s" % (" ".join(cmd), r.stdout, r.stderr))
        return r

    def test_compaction_output_passes_pre_commit(self):
        self.run_ok(sys.executable, "bin/wiki-ticket/compact.py")
        self.assertTrue(os.path.exists(".work/archive.jsonl"))
        for step in ("roadmap-render", "ia-inventory", "ia-manifest"):
            self.run_ok("bin/wiki-ticket/worklog", step)
        git("add", ".work", "docs")
        self.run_ok("hooks/pre-commit",
                    env={"WORKLOG_SKIP_BRANCH_GUARD": "1"})


if __name__ == "__main__":
    unittest.main()
