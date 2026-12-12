"""Run the independent scheduling checks and the bundled CLI fixtures."""
import io
import json
from pathlib import Path
import sys
import unittest

if __package__:
    from . import packing, plan, recovery
else:
    import packing, plan, recovery

HERE = Path(__file__).resolve().parent


def _load(name):
    with (HERE / name).open(encoding="utf-8") as stream:
        return plan.load(stream)


class Integration(unittest.TestCase):
    def test_packed_recovery(self):
        spec = _load("pack.json")
        original = [row["id"] for row in spec["jobs"]]
        for method in packing.METHODS:
            result = plan.batches(spec, method, "strong")
            self.assertEqual(result["lower_bound"], 3)
            self.assertEqual(result["optimality_proved"], result["batch_count"] == 3)
            ids = [key for batch in result["batches"] for key in batch["ids"]]
            self.assertCountEqual(ids, original)

        def worker(pending, attempt):
            for key in reversed(ids):
                if key in pending and (attempt > 1 or key != "C"):
                    yield key, {"done": key}

        answer = recovery.recover(original, worker)
        self.assertEqual(list(answer.values), original)
        self.assertEqual(answer.submissions, len(ids)+1)
        self.assertEqual(answer.missing, ())
        basic = plan.batches(spec, "auto", "basic")
        self.assertTrue(basic["optimality_proved"])
        self.assertEqual([x["ids"] for x in basic["batches"]], [["A","C"],["D","B"],["E"]])

    def test_dispatch_choice(self):
        spec = _load("dispatch.json")
        chosen = plan.schedule(spec)
        self.assertEqual(chosen["metrics"]["makespan_ms"], 15)
        self.assertTrue(chosen["optimal_makespan_proved"])
        self.assertEqual(plan.schedule(spec, "fifo")["metrics"]["makespan_ms"], 25)
        self.assertEqual([row["id"] for row in chosen["runs"]], ["A","C","B","D"])
        self.assertEqual(json.loads(json.dumps(chosen, allow_nan=False)), chosen)

    def test_reject_malformed_data(self):
        for bad in ('{"jobs":[],"limits":{},"jobs":[]}',
                    '{"jobs":[{}],"limits":{"work":NaN}}',
                    '{"jobs":[]}', '{"jobs":["item"],"limits":{}}'):
            with self.assertRaises(ValueError):
                plan.load(io.StringIO(bad))

    def test_best_fit_baseline(self):
        # Independent lexicographic best-fit specification. Equal-residual
        # runs exercise the binary-search jump in the optimized comparator.
        jobs = [packing.Item(i, w, s) for i, (w, s) in enumerate(
            [(10, 95)]*19 + [(85, 10)]*21 + [(70, 5)]*18 + [(15, 70)]*20 +
            [(1+13*i % 39, 1+7*i % 36) for i in range(63)])]
        caps = packing.Caps(100, 100, 5)
        ref = []
        for job in sorted(jobs, key=lambda x: max(x.work, x.size), reverse=True):
            choices = []
            for i, group in enumerate(ref):
                x = caps.work - sum(k.work for k in group)
                y = caps.size - sum(k.size for k in group)
                if len(group) < caps.count and x >= job.work and y >= job.size:
                    choices.append((x, y, i) if job.work >= job.size else (y, x, i))
            if choices:
                ref[min(choices)[2]].append(job)
            else:
                ref.append([job])
        self.assertEqual(packing.pack(jobs, caps, method="best"), ref)

    def test_waiting_can_win(self):
        spec = {"limits": {"window_ms": 10, "work": 10, "inflight": 2, "seats": 10},
                "jobs": [{"id": key, "arrival_ms": a, "duration_ms": d, "work": w}
                         for key, a, d, w in [("A",0,1,4), ("B",1,100,8), ("C",9,1,6)]]}
        self.assertEqual(plan.schedule(spec)["policy"], "fifo")
        self.assertFalse(plan.schedule(spec)["optimal_makespan_proved"])

    def test_empty(self):
        for filename, planner, key in (("pack.json", plan.batches, "batches"),
                                       ("dispatch.json", plan.schedule, "runs")):
            spec = _load(filename)
            spec["jobs"] = []
            self.assertEqual(planner(spec)[key], [])


if __name__ == "__main__":
    loader = unittest.defaultTestLoader
    tests = loader.discover(str(HERE), pattern="test_*.py")
    tests.addTests(loader.loadTestsFromTestCase(Integration))
    result = unittest.TextTestRunner(verbosity=1).run(tests)
    sys.exit(0 if result.wasSuccessful() else 1)
