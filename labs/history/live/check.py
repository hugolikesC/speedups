"""Exercise the worker against a full recomputation on temporary Git history."""
from pathlib import Path
import os
import subprocess
import sys
import unittest

from exchange import HERE, PYTHON, RESTART, run
from worker import encode, stream

sys.path.insert(0, str(RESTART / "oracle"))
from oracle import check as fixture
from oracle.reference import reference
from counts.counts import expected


class WorkerTest(fixture.ReferenceTests):
    def test_unknown_next_request(self):
        revs = [self.empty, self.first, self.second, self.second, self.first, self.empty]
        counts = expected(self.root, revs)
        for job in ("structure", "lines"):
            answers = [encode(row) for row in reference(self.root, revs, job)]
            for plan in ("tree", "memory", "resume"):
                actual, stats, times = run(self.root, revs, job, plan)
                self.assertEqual(actual, answers)
                self.assertEqual(len(times), len(revs) + 1)
                self.assertEqual(len(stats), len(revs))
                for observed, truth in zip(stats, counts):
                    keys = truth if plan == "tree" else ["paths", "checks", "payload_bytes"]
                    self.assertEqual({k: observed[k] for k in keys}, {k: truth[k] for k in keys})
                if plan == "tree":
                    self.assertEqual(stats[-1]["git_total"], 1)
                    self.assertEqual(stats[-1]["requests_total"],
                                     sum(1 + r["checks"] + r["trees_read"] for r in counts))
                if plan == "memory":
                    self.assertEqual(stats[-1]["git_total"], len(revs) +
                                     sum(bool(s["checks"]) for s in counts))

    def test_batch(self):
        ids = [self.empty, self.first, self.second]
        replies, stats, elapsed = run(self.root, ids, "structure", "together")
        self.assertEqual(replies, [encode(x) for x in reference(self.root, ids, "structure")])
        self.assertEqual(stats[0]["git_calls"], 3)
        self.assertEqual(len(elapsed), 4)

    def test_invalid(self):
        for plan in ("tree", "memory"):
            with self.assertRaises(ValueError):
                list(stream(self.root, "structure", plan, [b"HEAD"]))
            with self.assertRaises(ValueError):
                list(stream(self.root, "invalid", plan, []))
            self.assertEqual(list(stream(self.root, "structure", plan, [])), [])

    @unittest.skipIf(os.name == "nt", "select on a POSIX pipe")
    def test_flush_and_stop(self):
        import select
        for plan in ("tree", "memory"):
            cmd = [*PYTHON, HERE / "worker.py", "--repo", self.root, "--plan", plan]
            with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
                try:
                    for i in range(4):
                        proc.stdin.write(self.empty.encode() + b"\n")
                        proc.stdin.flush()
                        self.assertTrue(select.select([proc.stdout], [], [], 10)[0])
                        self.assertEqual(proc.stdout.readline(), b"[]\n")
                    proc.stdin.close()
                    self.assertEqual(proc.wait(timeout=10), 0)
                finally:
                    if proc.poll() is None:
                        proc.kill()


if __name__ == "__main__":
    unittest.main()
