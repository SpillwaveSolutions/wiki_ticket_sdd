#!/usr/bin/env python3
"""
Tests for bin/wiki-ticket/compact.py -- WORKLOG-SPEC section 7.

Every test runs against a throwaway .work/ in a tempdir (never the repo's
real log) and calls compact() as a module import with explicit paths.
The tempdir is not a git repo, so the dirty-tree check is skipped.
"""

import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bin", "wiki-ticket"))
import ulid  # noqa: E402
from compact import compact  # noqa: E402
from fold import fold, OPEN_STATUSES  # noqa: E402


def write_log(path, lines):
    with open(path, "w", encoding="utf-8") as fh:
        for line in lines:
            fh.write(json.dumps(line) + "\n")  # trailing newline: section 8.2


def read_events(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def strip(item):
    return {k: v for k, v in item.items() if not k.startswith("_")}


def snap(result):
    return {iid: strip(i) for iid, i in result.items.items()}


# Fixture evs sort BELOW any fresh ULID ('01A' < '01K...' == 2026 timestamps).
EVENTS = [
    {"ev": "01A1", "ts": "t", "actor": "r", "item": "A", "op": "create",
     "set": {"type": "task", "title": "a title", "status": "todo",
             "priority": "P2", "labels": ["triage"]}},
    {"ev": "01A2", "ts": "t", "actor": "r", "item": "B", "op": "create",
     "set": {"type": "bug", "title": "b title", "status": "todo"}},
    {"ev": "01A3", "ts": "t", "actor": "r", "item": "C", "op": "create",
     "set": {"type": "task", "title": "c title", "status": "todo",
             "priority": "P1"}},
    {"ev": "01A4", "ts": "t", "actor": "r", "item": "D", "op": "create",
     "set": {"type": "task", "title": "d title", "status": "todo"}},
    {"ev": "01A5", "ts": "t", "actor": "r", "item": "A", "op": "update",
     "set": {"status": "in_progress"},
     "add": {"labels": ["backend"]}, "del": {"labels": ["triage"]}},
    {"ev": "01A6", "ts": "t", "actor": "r", "item": "A", "op": "update",
     "set": {"priority": "P0"}},
    {"ev": "01A7", "ts": "t", "actor": "r", "item": "C", "op": "close",
     "set": {"status": "done", "resolution": "shipped"}},
    {"ev": "01A8", "ts": "t", "actor": "r", "item": "D", "op": "close",
     "set": {"status": "cancelled", "resolution": "wont-do"}},
]
MAX_EV = "01A8"


class CompactBase(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(prefix="worklog-compact-")
        self.addCleanup(shutil.rmtree, d, True)
        os.makedirs(os.path.join(d, ".work"))
        self.todo = os.path.join(d, ".work", "todo.jsonl")
        self.done = os.path.join(d, ".work", "done.jsonl")
        write_log(self.todo, EVENTS)
        write_log(self.done, [])


class TestFoldEquality(CompactBase):
    def test_fold_is_preserved(self):
        before = snap(fold([self.todo, self.done]))
        compact(self.todo, self.done)
        after = snap(fold([self.todo, self.done]))
        self.assertEqual(before, after)


class TestTodoRewrite(CompactBase):
    def test_open_items_become_single_snapshots(self):
        compact(self.todo, self.done)
        events = read_events(self.todo)
        open_ids = {i["id"] for i in fold([self.todo, self.done]).open_items()}
        self.assertEqual(open_ids, {"A", "B"})
        self.assertEqual(len(events), len(open_ids) + 1)  # + compact line
        ops = sorted(e["op"] for e in events)
        self.assertEqual(ops, ["compact", "snapshot", "snapshot"])
        # Old events are gone; the folded state survives in the snapshots.
        a = fold([self.todo]).items["A"]
        self.assertEqual(a["priority"], "P0")
        self.assertEqual(a["status"], "in_progress")
        self.assertEqual(a["labels"], ["backend"])

    def test_snapshot_evs_sort_after_watermark(self):
        compact(self.todo, self.done)
        for e in read_events(self.todo):
            self.assertGreater(e["ev"], MAX_EV)


class TestDoneRewrite(CompactBase):
    def test_closed_items_land_in_done(self):
        compact(self.todo, self.done)
        done_items = fold([self.done]).items
        self.assertEqual(sorted(done_items), ["C", "D"])
        self.assertEqual(done_items["C"]["resolution"], "shipped")
        self.assertEqual(done_items["D"]["status"], "cancelled")
        # ...and are absent from a fold of todo alone.
        self.assertEqual(sorted(fold([self.todo]).items), ["A", "B"])


class TestReopen(CompactBase):
    def reopen_c(self):
        compact(self.todo, self.done)
        # A second later than the compactor's snapshots: real reopens come long
        # after the nightly run; same-millisecond ULIDs would tie-break randomly.
        ev = ulid.new(int(time.time() * 1000) + 1000)
        with open(self.todo, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ev": ev, "ts": "t", "actor": "r",
                                 "item": "C", "op": "reopen", "set": {}}) + "\n")

    def test_reopen_after_compact_restores_pre_close_fields(self):
        self.reopen_c()
        c = fold([self.todo, self.done]).items["C"]
        self.assertEqual(c["status"], "todo")
        self.assertIn(c["status"], OPEN_STATUSES)
        self.assertEqual(c["title"], "c title")      # from the done snapshot
        self.assertEqual(c["priority"], "P1")
        self.assertNotIn("resolution", c)

    def test_a_branch_s_change_survives_any_number_of_compactions(self):
        """main compacts again and again while a branch waits. Its change to
        an item is newer than anything main has for that item."""
        start, real = 1790000000000, ulid.new

        def event(ms, item, op, **sets):
            return {"ev": real(start + ms), "item": item, "op": op,
                    "actor": "r", "ts": "2026-09-21T00:00:00Z", "set": sets}

        def append(*rows):
            with open(self.todo, "a", encoding="utf-8") as fh:
                fh.writelines(json.dumps(row) + "\n" for row in rows)
        conflict = {"field": "title", "local": "a", "remote": "b"}
        for change, want in ((event(3000, "I", "close", status="done"), "done"),
                             (event(3000, "I", "update", status="blocked"),
                              "blocked")):
            write_log(self.todo, [
                event(0, "I", "create", title="I", status="todo"),
                event(1, "I", "conflict", **conflict),
                event(2, "I", "conflict", **conflict)])
            write_log(self.done, [])
            last = ""
            for n in range(1, 5):
                append(event(n * 2000 - 500, "O%d" % n, "create", status="todo"))
                with mock.patch.object(
                        ulid, "new", lambda ms=None: real(start + n * 2000)):
                    compact(self.todo, self.done)
                with self.subTest(change=change["op"], compactions=n):
                    with open(self.todo, encoding="utf-8") as fh:
                        kept = fh.read()
                    append(change)
                    item = fold([self.todo, self.done]).items["I"]
                    self.assertEqual(item["status"], want)
                    self.assertEqual(item["_conflicts"], [conflict] * 2)
                    # A merge can bring the lines of the last compaction back.
                    append(*map(json.loads, last.splitlines()))
                    self.assertEqual(fold([self.todo, self.done]).items["I"],
                                     item)
                    with open(self.todo, "w", encoding="utf-8") as fh:
                        fh.write(kept)
                last = kept

    def test_a_compaction_does_not_change_what_a_branch_does_to_a_conflict(self):
        """A branch that merges after the compaction clears the conflict, or
        records an equal one, as it does without a compaction."""
        start, real = 1790000000000, ulid.new
        conflict = {"field": "title", "local": "a", "remote": "b"}

        def event(ms, op, **sets):
            return {"ev": real(start + ms), "item": "I", "op": op,
                    "actor": "r", "ts": "2026-09-21T00:00:00Z", "set": sets}
        base = [event(0, "create", title="I", status="todo"),
                event(1, "conflict", **conflict)]
        for change, left in ((event(1000, "update", title="c"), 0),
                             (event(1000, "update", status="blocked"), 1),
                             (event(1000, "conflict", **conflict), 2)):
            write_log(self.todo, base + [change])
            want = fold([self.todo]).items["I"]
            self.assertEqual(len(want.get("_conflicts") or []), left)
            write_log(self.todo, base)
            write_log(self.done, [])
            for n in range(1, 4):
                other = dict(event(n * 2000 - 1, "create"), item="O%d" % n)
                with open(self.todo, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(other) + "\n")
                with mock.patch.object(
                        ulid, "new", lambda ms=None: real(start + n * 2000)):
                    compact(self.todo, self.done)
                with self.subTest(change=change["set"], compactions=n):
                    rows = read_events(self.todo)
                    write_log(self.todo, rows + [change])
                    self.assertEqual(
                        fold([self.todo, self.done]).items["I"], want)
                    write_log(self.todo, rows)

    def test_an_older_copy_of_a_conflict_counts_once(self):
        """0.24.14 and older wrote a copy that does not name its place."""
        conflict = {"field": "title", "local": "a", "remote": "b"}
        write_log(self.todo, [
            {"ev": "01J8X0M2QQ4T7N0B6V5C3D2%dXF" % n, "item": "I", "op": op,
             "actor": "r", "ts": "2025-01-01T00:00:00Z", "set": sets}
            for n, op, sets in ((1, "create", {"title": "I", "status": "todo"}),
                                (2, "conflict", conflict))])
        write_log(self.done, [])
        compact(self.todo, self.done)
        rows = read_events(self.todo)
        old = [dict(e, ev=ulid.new()) for e in rows if e["op"] == "conflict"]
        self.assertEqual(len(old), 1)
        self.assertIn("through", old[0])
        del old[0]["through"]
        write_log(self.todo, rows + old)
        self.assertEqual(fold([self.todo]).items["I"]["_conflicts"], [conflict])

    def test_two_equal_copies_from_an_older_version_stay_two(self):
        """0.24.14 wrote each equal conflict as a copy that names no place."""
        conflict = {"field": "title", "local": "a", "remote": "b"}
        start = {"ev": ulid.new(), "item": "I", "op": "create", "actor": "r",
                 "ts": "2025-01-01T00:00:00Z",
                 "set": {"title": "I", "status": "todo"}}
        copies = [dict(start, ev=ulid.new(), op="conflict", set=conflict,
                       actor="compactor") for _ in range(2)]
        write_log(self.todo, [start] + copies)
        write_log(self.done, [])
        want = fold([self.todo]).items["I"]
        self.assertEqual(want["_conflicts"], [conflict] * 2)

        def snapshot_id():
            return [e["ev"] for e in read_events(self.todo)
                    if e["op"] == "snapshot" and e["item"] == "I"]
        for run in (1, 2):
            with self.subTest(compactions=run):
                # Another item changes, so the compaction rewrites the log.
                write_log(self.todo, read_events(self.todo) + [
                    dict(start, ev=ulid.new(), item="J%d" % run)])
                before = snapshot_id()
                compact(self.todo, self.done)
                self.assertNotEqual(snapshot_id(), before)
                self.assertEqual(fold([self.todo]).items["I"], want)
                rows = read_events(self.todo)
                write_log(self.todo, rows + copies)      # a merge brings them back
                self.assertEqual(fold([self.todo]).items["I"], want)
                write_log(self.todo, rows)

    def test_an_older_copy_does_not_bring_back_a_cleared_conflict(self):
        """A branch clears the conflict, and then the older copy merges back."""
        conflict = {"field": "title", "local": "a", "remote": "b"}
        start, seen = [{"ev": ulid.new(), "item": "I", "op": op, "actor": "r",
                        "ts": "2025-01-01T00:00:00Z", "set": sets}
                       for op, sets in (("create", {"title": "I", "status": "todo"}),
                                        ("conflict", conflict))]
        clear = dict(start, ev=ulid.new(), op="update", set={"title": "c"})
        copy = dict(seen, ev=ulid.new(), actor="compactor")
        write_log(self.todo, [start, seen])
        write_log(self.done, [])
        compact(self.todo, self.done)
        write_log(self.todo, read_events(self.todo) + [clear, copy])
        self.assertNotIn("_conflicts", fold([self.todo]).items["I"])

    def test_recompact_prunes_stale_done_snapshot(self):
        self.reopen_c()
        before = snap(fold([self.todo, self.done]))
        compact(self.todo, self.done)
        self.assertEqual(before, snap(fold([self.todo, self.done])))
        # C is open again: no trace of it may remain in done.jsonl.
        self.assertNotIn("C", [e.get("item") for e in read_events(self.done)])
        # Its state now lives in a todo snapshot.
        c = fold([self.todo]).items["C"]
        self.assertEqual(c["title"], "c title")
        self.assertEqual(c["status"], "todo")


class TestFileInvariants(CompactBase):
    def test_every_line_parses_and_ends_with_newline(self):
        compact(self.todo, self.done)
        for path in (self.todo, self.done):
            with open(path, "rb") as fh:
                data = fh.read()
            self.assertTrue(data.endswith(b"\n"), path)
            for line in data.decode().splitlines():
                json.loads(line)  # every written line parses

    def test_watermark_line_present(self):
        wm = compact(self.todo, self.done)
        self.assertEqual(wm, MAX_EV)
        for path in (self.todo, self.done):
            marks = [e["through"] for e in read_events(path)
                     if e["op"] == "compact"]
            self.assertEqual(marks, [MAX_EV], path)


class TestTheBugThisPrevents(unittest.TestCase):
    """Item 01KY5HW7KS / #101.

    01KXSP277AE68GPTHC1QJV1NX is a one-character typo of a real epic id
    (missing a `J`). It got a `link` event and a `close` event -- never a
    `create` -- so the fold leaves it `_orphan: true` with no level/kind at
    all: `_normalize_taxonomy` only defaults on `create`, and this id never
    had one.

    Before the fix, compact.py's snapshot builder wrote that orphan's folded
    state verbatim (correctly, no level/kind) into a `snapshot` event -- but
    `_normalize_taxonomy` ran unconditionally on every `snapshot` op when
    re-folding to verify, injecting level:task/kind:triage into the
    fold-of-new-logs that fold-of-old-logs never had. `fold(new) != fold(old)`
    -> verify aborts -> compaction never advances the watermark.
    """

    def setUp(self):
        d = tempfile.mkdtemp(prefix="worklog-compact-orphan-")
        self.addCleanup(shutil.rmtree, d, True)
        os.makedirs(os.path.join(d, ".work"))
        self.todo = os.path.join(d, ".work", "todo.jsonl")
        self.done = os.path.join(d, ".work", "done.jsonl")
        write_log(self.todo, [
            {"ev": "01B1", "ts": "t", "actor": "r",
             "item": "01KXSP277AE68GPTHC1QJV1NX", "op": "link",
             "set": {}, "add": {"labels": []}, "src": {"issue": 34}},
            {"ev": "01B2", "ts": "t", "actor": "r",
             "item": "01KXSP277AE68GPTHC1QJV1NX", "op": "close",
             "set": {"status": "cancelled"}},
        ])
        write_log(self.done, [])

    def test_closed_orphan_compacts_without_verify_failure(self):
        # Would raise SystemExit(1) ("VERIFY FAILED") on the unfixed code.
        compact(self.todo, self.done)

    def test_closed_orphan_snapshot_invents_no_level_or_kind(self):
        compact(self.todo, self.done)
        item = fold([self.done]).items["01KXSP277AE68GPTHC1QJV1NX"]
        self.assertEqual(item["status"], "cancelled")
        self.assertNotIn("level", item)
        self.assertNotIn("kind", item)

    def test_fold_is_unchanged_by_compaction(self):
        before = snap(fold([self.todo, self.done]))
        compact(self.todo, self.done)
        after = snap(fold([self.todo, self.done]))
        self.assertEqual(before, after)


class TestConflictPreservation(CompactBase):
    """Open `_conflicts` are private fold state. Snapshots are built from
    `_public()`, which strips them; without re-emitting `conflict` events
    above the snapshot, every open conflict dies at the next compact."""

    CONFLICT = {
        "ev": "01A9", "ts": "t", "actor": "sync", "item": "A",
        "op": "conflict",
        "set": {"field": "title", "local": "a title",
                "remote": "remote title", "remote_rev": "r1"},
    }

    def test_open_conflicts_survive_compaction(self):
        with open(self.todo, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(self.CONFLICT) + "\n")
        before = fold([self.todo, self.done])
        self.assertEqual(before.items["A"]["_conflicts"][0]["remote"],
                         "remote title")
        compact(self.todo, self.done)
        after = fold([self.todo, self.done])
        self.assertEqual(before.items["A"]["_conflicts"],
                         after.items["A"]["_conflicts"])
        ops = [e["op"] for e in read_events(self.todo) if e.get("item") == "A"]
        self.assertIn("snapshot", ops)
        self.assertIn("conflict", ops)
        # Conflict must sort after the snapshot, or the snapshot would
        # drop it again (fold starts a snapshot from a fresh dict).
        a_events = [e for e in read_events(self.todo) if e.get("item") == "A"]
        ops_in_ev_order = [e["op"] for e in sorted(a_events, key=lambda x: x["ev"])]
        self.assertLess(ops_in_ev_order.index("snapshot"),
                        ops_in_ev_order.index("conflict"))

    def test_closed_item_conflicts_land_in_done(self):
        with open(self.todo, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "ev": "01A9", "ts": "t", "actor": "sync", "item": "C",
                "op": "conflict",
                "set": {"field": "title", "local": "c title",
                        "remote": "other", "remote_rev": "r2"},
            }) + "\n")
        compact(self.todo, self.done)
        c = fold([self.done]).items["C"]
        self.assertEqual(c["status"], "done")
        self.assertEqual(c["_conflicts"][0]["remote"], "other")
        self.assertIn("conflict", [e["op"] for e in read_events(self.done)
                                   if e.get("item") == "C"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
