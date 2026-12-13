#!/usr/bin/env python3
"""worklog checkpoint -- validate, refuse, and append. HH-T-001-1."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHA = "a" * 40
URL = "https://github.com/SpillwaveSolutions/wiki_ticket_sdd/commit/" + SHA


def write_log(lines):
    fd, path = tempfile.mkstemp(suffix=".jsonl")
    with os.fdopen(fd, "w") as fh:
        for line in lines:
            fh.write(json.dumps(line) + "\n")
    return path


class TestFoldAppends(unittest.TestCase):
    def test_two_checkpoints_stay_in_order(self):
        sys.path.insert(0, os.path.join(ROOT, "bin", "wiki-ticket"))
        from fold import fold
        path = write_log([
            {"ev": "01J8X2K4A0", "ts": "t", "actor": "ada", "item": "A",
             "op": "create", "set": {"title": "Resume", "status": "todo",
                                     "level": "task", "kind": "feature"}},
            {"ev": "01J8X2M900", "ts": "t1", "actor": "ada", "item": "A",
             "op": "checkpoint", "set": {"recorded_by": "ada", "next": {"text": "first"}}},
            {"ev": "01J8X4RR10", "ts": "t2", "actor": "bea", "item": "A",
             "op": "checkpoint", "set": {"recorded_by": "bea", "next": {"text": "second"}}},
        ])
        item = fold([path]).items["A"]
        self.assertEqual(
            [c["recorded_by"] for c in item["checkpoint_history"]],
            ["ada", "bea"])
        self.assertNotIn("transcript", json.dumps(item["checkpoint_history"]))


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="worklog-checkpoint-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        shutil.copytree(os.path.join(ROOT, "bin"), os.path.join(self.dir, "bin"))
        os.makedirs(os.path.join(self.dir, ".work"))

    def run_wl(self, *args):
        return subprocess.run(
            [sys.executable, os.path.join(self.dir, "bin", "wiki-ticket", "worklog"),
             "--actor", "ada", *args],
            cwd=self.dir, capture_output=True, text=True)

    def wl(self, *args):
        p = self.run_wl(*args)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p.stdout.strip()

    def log(self):
        path = os.path.join(self.dir, ".work", "todo.jsonl")
        if not os.path.exists(path):
            return ""
        with open(path, encoding="utf-8") as fh:
            return fh.read()


class TestCheckpointCommand(Sandbox):
    def setUp(self):
        super().setUp()
        self.item = self.wl("add", "Resume the ticket")

    def ok(self, *extra):
        return self.wl(
            "checkpoint", self.item,
            "--url", URL, "--sha", SHA,
            "--baseline-revision", SHA, "--baseline-command", "pytest -q",
            "--baseline-result", "green", *extra)

    def test_stores_time_and_worker(self):
        self.ok("--next-action", "write the fold")
        shown = json.loads(self.wl("show", self.item))
        history = shown["checkpoint_history"]
        self.assertEqual(len(history), 1)
        rec = history[0]
        self.assertEqual(rec["recorded_by"], "ada")
        self.assertTrue(rec["recorded_at"])
        self.assertEqual(rec["next"], {"type": "action", "text": "write the fold",
                                        "link": "", "cleared_by": ""})
        self.assertNotIn("transcript", rec)
        self.assertEqual(rec["revision"]["url"], URL)
        self.assertEqual(rec["baseline"]["result"], "green")

    def test_two_next_actions_store_nothing(self):
        before = self.log()
        p = self.run_wl(
            "checkpoint", self.item,
            "--url", URL, "--sha", SHA,
            "--baseline-revision", SHA, "--baseline-command", "pytest -q",
            "--baseline-result", "green",
            "--next-action", "one", "--next-action", "two")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("name one next action or one blocker", p.stderr)
        self.assertEqual(self.log(), before)
        shown = json.loads(self.wl("show", self.item))
        self.assertNotIn("checkpoint_history", shown)

    def test_bare_number_stores_nothing(self):
        before = self.log()
        p = self.run_wl(
            "checkpoint", self.item,
            "--url", "PR #5", "--sha", SHA,
            "--baseline-revision", SHA, "--baseline-command", "pytest -q",
            "--baseline-result", "green",
            "--next-action", "write the fold")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("give the full link", p.stderr)
        self.assertEqual(self.log(), before)

    def test_secret_stores_nothing(self):
        before = self.log()
        p = self.run_wl(
            "checkpoint", self.item,
            "--url", URL, "--sha", SHA,
            "--baseline-revision", SHA, "--baseline-command", "pytest -q",
            "--baseline-result", "green",
            "--next-action", "token=ghp_abcdefghijklmnopqrstuvwxyz")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("remove the secret", p.stderr)
        self.assertEqual(self.log(), before)

    def test_blocker_without_a_link_stores_nothing(self):
        before = self.log()
        p = self.run_wl(
            "checkpoint", self.item,
            "--url", URL, "--sha", SHA,
            "--baseline-revision", SHA, "--baseline-command", "pytest -q",
            "--baseline-result", "green",
            "--blocker", "waiting on the board")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("link the authoritative record", p.stderr)
        self.assertEqual(self.log(), before)

    def test_blocker_is_stored_without_the_claim(self):
        self.wl("update", self.item, "--owner", "bea")
        self.ok("--blocker", "waiting on the board",
                "--blocker-link", "https://github.com/SpillwaveSolutions/planning-board/issues/430",
                "--cleared-by", "bea")
        shown = json.loads(self.wl("show", self.item))
        self.assertEqual(shown["checkpoint_history"][0]["next"]["type"], "blocker")

    def test_action_by_someone_else_is_refused(self):
        self.wl("update", self.item, "--owner", "bea")
        before = self.log()
        p = self.run_wl(
            "checkpoint", self.item,
            "--url", URL, "--sha", SHA,
            "--baseline-revision", SHA, "--baseline-command", "pytest -q",
            "--baseline-result", "green",
            "--next-action", "write the fold")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("claim held by bea", p.stderr)
        self.assertEqual(self.log(), before)


class TestCitationRoots(unittest.TestCase):
    def test_src_is_cited_when_git_tracks_it(self):
        sys.path.insert(0, os.path.join(ROOT, "bin", "wiki-ticket"))
        import doc_verify
        d = tempfile.mkdtemp(prefix="doc-verify-roots-")
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        subprocess.check_call(["git", "init"], cwd=d,
                              stdout=subprocess.DEVNULL)
        os.makedirs(os.path.join(d, "src"))
        with open(os.path.join(d, "src", "main.py"), "w") as fh:
            fh.write("x = 1\n")
        subprocess.check_call(["git", "add", "src/main.py"], cwd=d)
        subprocess.check_call(
            ["git", "-c", "user.email=t@example.com", "-c", "user.name=T",
             "commit", "-m", "add src"], cwd=d, stdout=subprocess.DEVNULL)
        here = os.getcwd()
        os.chdir(d)
        try:
            got = doc_verify.citations("`src/main.py`, lines 1-1")
        finally:
            os.chdir(here)
        self.assertEqual(got[0]["path"], "src/main.py")

    def test_config_roots_replace_the_default(self):
        sys.path.insert(0, os.path.join(ROOT, "bin", "wiki-ticket"))
        import doc_verify
        d = tempfile.mkdtemp(prefix="doc-verify-cfg-")
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        os.makedirs(os.path.join(d, ".work"))
        with open(os.path.join(d, ".work", "config.yml"), "w") as fh:
            fh.write("doc_verify:\n  citation_roots: src,e2e\n")
        here = os.getcwd()
        os.chdir(d)
        try:
            self.assertEqual(doc_verify.citation_roots(), ("src", "e2e"))
            self.assertEqual(doc_verify.citations("`bin/fold.py:1`"), [])
            self.assertEqual(
                doc_verify.citations("`src/main.py:4`")[0]["path"], "src/main.py")
        finally:
            os.chdir(here)

    def test_zero_matches_warn_and_do_not_fail_strict(self):
        sys.path.insert(0, os.path.join(ROOT, "bin", "wiki-ticket"))
        import doc_verify
        d = tempfile.mkdtemp(prefix="doc-verify-empty-")
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        path = os.path.join(d, "notes.md")
        with open(path, "w") as fh:
            fh.write("See `src/main.py:4`.\n```\ncode\n```\n")
        here = os.getcwd()
        os.chdir(d)
        try:
            findings, summary = doc_verify.verify(records={
                "k": {"source": "notes.md", "doc_type": "guide"}})
        finally:
            os.chdir(here)
        self.assertEqual(summary["uncited"], 1)
        self.assertEqual(findings[0]["verdict"], "uncited")
        self.assertEqual(doc_verify.failing(findings), [])


class TestLiveBanner(unittest.TestCase):
    def test_live_banner_has_no_em_dash(self):
        sys.path.insert(0, os.path.join(ROOT, "bin", "wiki-ticket"))
        import ia_render
        rec = {"truth_state": "current", "doc_type": "guide",
               "source": "README.md"}
        text = ia_render.banner(rec, {})
        self.assertNotIn("\u2014", text)
        self.assertIn("living version", text)


if __name__ == "__main__":
    unittest.main()
