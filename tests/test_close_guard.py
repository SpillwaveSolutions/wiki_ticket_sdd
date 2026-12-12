#!/usr/bin/env python3
"""`worklog close` refuses a parent whose children are still open.

A parent closed over open children makes the tree read as finished while
work is outstanding, and the next session or a handoff never sees it. The
guard lists the open descendants; `--force` is the deliberate override.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bin", "wiki-ticket"))


def _load_worklog():
    """The CLI has no .py suffix and parses argv at import, so load it with
    a harmless argv and SystemExit swallowed to reach open_descendants."""
    import importlib.machinery
    import importlib.util
    path = os.path.join(ROOT, "bin", "wiki-ticket", "worklog")
    loader = importlib.machinery.SourceFileLoader("worklog_cli", path)
    spec = importlib.util.spec_from_loader("worklog_cli", loader)
    mod = importlib.util.module_from_spec(spec)
    argv = sys.argv
    sys.argv = ["worklog", "--version"]
    try:
        loader.exec_module(mod)
    except SystemExit:
        pass
    finally:
        sys.argv = argv
    return mod


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="worklog-close-guard-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        shutil.copytree(os.path.join(ROOT, "bin"), os.path.join(self.dir, "bin"))
        os.makedirs(os.path.join(self.dir, ".work"))

    def run_wl(self, *args):
        return subprocess.run(
            [sys.executable, os.path.join(self.dir, "bin", "wiki-ticket", "worklog"),
             "--actor", "tester", *args],
            cwd=self.dir, capture_output=True, text=True)

    def wl(self, *args):
        p = self.run_wl(*args)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p.stdout.strip()

    def status(self, iid):
        return json.loads(self.wl("show", iid))["status"]

    def log(self):
        with open(os.path.join(self.dir, ".work", "todo.jsonl"),
                  encoding="utf-8") as fh:
            return fh.read()


class TestCloseGuard(Sandbox):
    def setUp(self):
        super().setUp()
        self.epic = self.wl("add", "The epic", "--level", "epic",
                            "--kind", "feature")
        self.a = self.wl("add", "Child A", "--parent", self.epic)
        self.b = self.wl("add", "Child B", "--parent", self.epic)

    def test_refuses_and_lists_every_open_child(self):
        self.wl("update", self.b, "--status", "in_progress")
        before = self.log()
        p = self.run_wl("close", self.epic)
        self.assertNotEqual(p.returncode, 0)
        err = p.stderr
        self.assertIn("2 open child items", err)
        for iid, title in ((self.a, "Child A"), (self.b, "Child B")):
            self.assertIn(iid, err)
            self.assertIn(title, err)
        self.assertIn("[in_progress]", err)
        self.assertIn("--force", err)
        self.assertEqual(self.log(), before, "refused close still wrote")
        self.assertEqual(self.status(self.epic), "todo")

    def test_cancel_is_guarded_too(self):
        p = self.run_wl("close", self.epic, "--status", "cancelled")
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(self.status(self.epic), "todo")

    def test_short_id_prefix_is_guarded(self):
        p = self.run_wl("close", self.epic[:12])
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(self.a, p.stderr)

    def test_closes_once_children_are_closed_or_cancelled(self):
        self.wl("close", self.a)
        p = self.run_wl("close", self.epic)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("1 open child item:", p.stderr)
        self.assertNotIn(self.a, p.stderr)
        self.wl("close", self.b, "--status", "cancelled")
        self.wl("close", self.epic, "--resolution", "all children landed")
        shown = json.loads(self.wl("show", self.epic))
        self.assertEqual(shown["status"], "done")
        self.assertEqual(shown["resolution"], "all children landed")

    def test_force_closes_and_leaves_children_open(self):
        self.wl("close", self.epic, "--force", "--resolution", "split out")
        self.assertEqual(self.status(self.epic), "done")
        self.assertEqual(self.status(self.a), "todo")
        self.assertEqual(json.loads(self.wl("show", self.a))["parent"],
                         self.epic)

    def test_open_grandchild_under_closed_child_is_caught(self):
        grand = self.wl("add", "Grandchild", "--parent", self.a,
                        "--level", "subtask")
        self.wl("close", self.a, "--force")
        self.wl("close", self.b)
        p = self.run_wl("close", self.epic)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(grand, p.stderr)
        self.assertNotIn(self.a, p.stderr)

    def test_reopened_child_blocks_again(self):
        self.wl("close", self.a)
        self.wl("close", self.b)
        self.wl("reopen", self.b)
        p = self.run_wl("close", self.epic)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(self.b, p.stderr)

    def test_leaf_and_unrelated_items_close_normally(self):
        other = self.wl("add", "Unrelated")
        self.wl("close", other)
        self.wl("close", self.a)
        self.assertEqual(self.status(other), "done")
        self.assertEqual(self.status(self.a), "done")


class TestOpenDescendants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wl = _load_worklog()

    def items(self, *rows):
        return {i: {"id": i, "parent": p, "status": s, "title": i}
                for i, p, s in rows}

    def ids(self, items, root):
        return [i["id"] for i in self.wl.open_descendants(items, root)]

    def test_sorted_and_status_filtered(self):
        items = self.items(("R", None, "todo"), ("C", "R", "blocked"),
                           ("A", "R", "in_progress"), ("B", "R", "done"),
                           ("D", "B", "todo"), ("X", None, "todo"))
        self.assertEqual(self.ids(items, "R"), ["A", "C", "D"])

    def test_parent_cycle_terminates(self):
        items = self.items(("R", "C", "todo"), ("C", "R", "todo"))
        self.assertEqual(self.ids(items, "R"), ["C"])

    def test_no_children(self):
        self.assertEqual(self.ids(self.items(("R", None, "todo")), "R"), [])


if __name__ == "__main__":
    unittest.main()
