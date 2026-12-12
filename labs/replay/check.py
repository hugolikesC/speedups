"""Run offline functional, fault-injection and differential tests."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

import bench
import csv_bench
import sparse
from fixture import CHANGES, make_handlers, make_workflow
from replay import (CorruptRecord, InvalidWorkflow, Node, ReplayConflict, ReplayMiss,
                    Session, Store, run)


class StoreTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "cache ?#1.sqlite"
        self.nodes = [Node("n", "copy", "1", b"value")]
        self.handlers = {"copy": lambda params, inputs: params}

    def test_reopen_readonly_and_missing_input(self):
        with self.assertRaises(sqlite3.OperationalError):
            Store(self.path, readonly=True)
        self.assertFalse(self.path.exists())
        with Store(self.path) as db:
            original = run(self.nodes, self.handlers, db, mode="record")
        baseline = self.path.read_bytes()
        with Store(self.path, readonly=True) as db:
            got = run(self.nodes, {}, db, mode="replay")
            self.assertEqual(got.outputs, original.outputs)
            self.assertEqual(got.keys, original.keys)
            self.assertEqual(got.executed, ())
            with self.assertRaises(ValueError):
                run(self.nodes, self.handlers, db, mode="update")
            with self.assertRaises(ReplayMiss) as error:
                run([Node("n", "copy", "1", b"Value")], {}, db, mode="replay")
            self.assertEqual(error.exception.name, "n")
        self.assertEqual(self.path.read_bytes(), baseline)

    def test_incomplete_or_damaged_records_fail_closed(self):
        for sql in ("DELETE FROM replay_values_v1",
                    "UPDATE replay_values_v1 SET data = x'42626164'",
                    "UPDATE replay_records_v1 SET seal = zeroblob(32)"):
            with self.subTest(sql=sql), Store(":memory:") as db:
                run(self.nodes, self.handlers, db, mode="record")
                db._db.execute(sql)
                for mode in ("replay", "update", "record"):
                    with self.assertRaises(CorruptRecord):
                        run(self.nodes, self.handlers, db, mode=mode)

    def test_distinct_bindings_deduplicate_values(self):
        with Store(":memory:") as db:
            nodes = self.nodes + [Node("m", "copy", "1", b"value"),
                                  Node("k", "copy", "2", b"value")]
            result = run(nodes, self.handlers, db, mode="update")
            self.assertEqual(len(result.executed), 2)
            self.assertEqual(len(result.hits), 1)
            self.assertEqual(db.stats(), {"records": 2, "objects": 1, "payload_bytes": 6})
            self.assertEqual(result.keys["n"], result.keys["m"])
            self.assertNotEqual(result.keys["n"], result.keys["k"])
            self.assertEqual(len(set(result.digests.values())), 1)

    def test_competing_writer_cannot_overwrite_or_partially_commit(self):
        # Interleave two connections deterministically, with no timing assumptions.
        with Store(self.path) as a, Store(self.path) as b:
            def interleave(params, inputs):
                if params == b"value":
                    run(self.nodes, self.handlers, b, mode="update")
                    return b"different"
                return params

            other = Node("earlier", "copy", "1", b"another")
            with self.assertRaises(ReplayConflict):
                run([other, *self.nodes], {"copy": interleave}, a, mode="update")
            self.assertEqual(run(self.nodes, {}, a, mode="replay").outputs, {"n": b"value"})
            self.assertEqual(a.stats()["objects"], 1)
            with self.assertRaises(ReplayMiss):
                run([other], {}, b, mode="replay")

    def test_format_stability_and_exact_types(self):
        nodes = [Node("src", "read", "1", {"value": [False, 797, 1.5, "é"]}),
                 Node("out", "emit", "3", b"\xff", {"data": "src"})]
        handlers = {"read": lambda p, x: p["value"], "emit": lambda p, x: p}
        actual = run(nodes, handlers, mode="fresh")
        self.assertEqual(actual.keys["out"],
                         "b343133b41b17d8b1a50e737d9f3890f1ddc86559e657d99a5827233151a1387")
        variants = (1, 1.0, True, 0.0, -0.0, "é", "e\u0301", ["a"], {"0": "a"})
        outputs = [Node(str(i), "read", "1", {"value": v}) for i, v in enumerate(variants)]
        result = run(outputs, handlers, mode="fresh")
        self.assertEqual(len(set(result.keys.values())), len(variants))
        self.assertEqual(len(set(result.digests.values())), len(variants))

    def test_invalid_modes_and_topology(self):
        with Store(":memory:") as db:
            for mode, cache in (("audit", "all"), ("replay", "checkpoints"),
                                ("update", "arbitrary")):
                with self.assertRaises(ValueError):
                    run(self.nodes, self.handlers, db, mode=mode, cache=cache)
            for malformed in (Node("\ud800", "copy", "1", b""), Node("a", "", "1", {}),
                              Node("a", "copy", "1", {}, checkpoint=1)):
                with self.assertRaises(InvalidWorkflow):
                    run([malformed], self.handlers, db, mode="fresh")
            cyclic = []
            cyclic.append(cyclic)
            with self.assertRaises(ValueError):
                run([Node("a", "copy", "1", {"bad": cyclic})], {}, db, mode="update")

    def test_policy_metadata_and_identical_patch_cost_nothing(self):
        with Store(":memory:") as db:
            s = Session(self.nodes, self.handlers, db)
            s.apply(mode="update")
            flagged = Node("n", "copy", "1", b"value", checkpoint=True)
            for patch in ([], self.nodes, [flagged]):
                self.assertEqual(s.apply(patch, mode="replay").visited, ())

    def test_deep_graph_reuses_a_value_without_recursion(self):
        n = 1200
        chain = [Node(str(i), "step", "1", {}, {"v": str(i - 1)} if i else {})
                 for i in range(n)]
        with Store(":memory:") as db:
            s = Session(reversed(chain), {"step": lambda p, x: 5}, db)
            self.assertEqual(len(s.apply(mode="update").executed), 2)
            patch = [Node("0", "step", "2", {})]
            self.assertEqual(s.apply(patch, mode="update").visited, ("0",))
            self.assertEqual(s.output(str(n - 1)), 5)


class FixtureTests(unittest.TestCase):
    def test_shards_including_partial_group_and_small_payloads(self):
        handlers = make_handlers()
        for count, size in ((1, 1), (5, 1024), (16, 4096)):
            groups = (count + 3) // 4
            total = 2 * count + 2 * groups + 1
            work = dict(one=5, equivalent=1, version=count, config=total-count, all=total)
            base = make_workflow(count, size=size)
            with Store(":memory:") as db:
                initial = run(base, handlers, db, mode="record")
                self.assertEqual(len(initial.executed), total)
                for kind in CHANGES:
                    with self.subTest(count=count, size=size, change=kind):
                        nodes = make_workflow(count, kind, size=size)
                        updated = run(nodes, handlers, db, mode="update")
                        fresh = run(nodes, handlers, mode="fresh")
                        replay = run(nodes, {}, db, mode="replay")
                        self.assertEqual(len(updated.executed), work[kind])
                        self.assertEqual(updated.outputs, fresh.outputs)
                        self.assertEqual(replay.outputs, fresh.outputs)
                        report = updated.outputs["report"]
                        self.assertEqual(report["raw_bytes"], count * size)
                        self.assertEqual(len(report["manifest"]), count)
                        self.assertEqual(report == initial.outputs["report"],
                                         kind in ("equivalent", "version"))


class BenchmarkTests(unittest.TestCase):
    def test_telemetry_aggregate_and_output_formats(self):
        data = bench.benchmark(count=1, size=1, trials=1)
        self.assertEqual(data["verified_steps"], 18 * 8)
        self.assertEqual(len(data["patch_discovery_ns"]), 18)
        payload = json.loads(json.dumps(data, allow_nan=False))
        totals = [r for r in payload["rows"] if r["case"] == "total"]
        self.assertEqual({r["method"] for r in totals}, set(bench.METHODS))
        for row in totals:
            samples = payload["raw_trials"][0][row["method"]]
            expected = [sum(col) for col in zip(*samples)]
            self.assertEqual(expected, [row["trial_ns"][0], row["visited"],
                                        row["executed"], row["compressed"], row["hits"]])
        printed = StringIO()
        with redirect_stdout(printed):
            bench.display(data)
        self.assertIn("dirty_memo", printed.getvalue())
        for left, right in ((True, 1), (0.0, -0.0), (0, 0.0)):
            self.assertFalse(bench.same_value({"v": [left]}, {"v": [right]}))

    def test_incremental_baselines_accept_one_shot_nodes(self):
        for cls in (bench.Dirty, sparse.Cutoff):
            with self.subTest(baseline=cls.__name__):
                run = cls(iter(sparse.sensors(1, 1)), sparse.HANDLERS)
                run.apply([])
                run.apply([Node("0/x", "read", "1", {"reading": 50000})])
                self.assertEqual(run.outputs["report"], 110049)

    def test_sparse_cutoff_accepts_one_shot_edits(self):
        cutoff = sparse.Cutoff(sparse.sensors(1, 1), sparse.HANDLERS)
        cutoff.apply(iter(()))
        edit = Node("0/x", "read", "1", {"reading": 50000})
        visited = cutoff.apply(iter([edit]))
        self.assertEqual(visited, ["0/x", "0/raw", "0/g1", "station0", "report"])
        self.assertEqual(cutoff.outputs["0/x"], 50000)
        self.assertEqual(cutoff.outputs["report"], 110049)
        self.assertEqual(cutoff.apply(iter(())), [])

    def test_sparse_integer_baselines(self):
        data = sparse.experiment(2, 7, 1)
        transfer = data["work"]["transfer"]
        self.assertEqual(transfer["dirty"]["visited"], 12)
        self.assertEqual(transfer["session"]["visited"], 3)
        self.assertEqual(transfer["session"], transfer["cutoff"])
        self.assertEqual(data["work"]["undo-increase"]["session"]["executed"], 0)
        printed = StringIO()
        with redirect_stdout(printed):
            sparse.display(data)
        self.assertIn("edit-total", printed.getvalue())

    def test_csv_costs_include_cold_and_reversion(self):
        rows = list(csv_bench.benchmark(2, 3, 1))
        self.assertEqual([row[2] for row in rows], [3, 0, 2, 1, 3, 0, 9])


if __name__ == "__main__":
    loader = unittest.defaultTestLoader
    suite = loader.loadTestsFromName("__main__")
    suite.addTests(loader.discover(str(Path(__file__).resolve().parent), "test_*.py"))
    outcome = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if outcome.wasSuccessful() else 1)
