"""Test single-process and restart behavior on generated local revisions."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from snapshot import HERE, encode, namespace, one

# Reuse the temporary bare-repository fixture from the independent reference.
sys.path.insert(0, str(HERE / "oracle"))
from oracle import check as fixture
from oracle.reference import reference


class Snapshots(fixture.ReferenceTests):
    def worker(self, job, *args):
        cmd = [sys.executable, "-I", "-B", "-S", str(HERE / "snapshot.py"), "--repo",
               str(self.root), "--job", job, "--stats", *args]
        proc = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        header = b"snapshot-work "
        self.assertTrue(proc.stderr.startswith(header))
        return proc.stdout, json.loads(proc.stderr[len(header):])

    def test_output_and_work(self):
        for job in ("lines", "structure"):
            revs = [self.empty, self.first, self.second]
            expected = reference(self.root, revs, job)
            serialized = [encode(row) for row in expected]
            together, stats = self.worker(job, "--together", *revs)
            self.assertEqual(together, b"".join(serialized))
            self.assertEqual((stats["paths"], stats["checks"]), (5, 3))
            with TemporaryDirectory() as tmp:
                folder = Path(tmp) / "saved results"
                for i, rev in enumerate(revs):
                    output, fresh = self.worker(job, rev)
                    self.assertEqual(output, serialized[i])
                    self.assertEqual(fresh["checks"], [0, 3, 1][i])
                    resumed, counts = self.worker(job, "--cache", folder, rev)
                    self.assertEqual(resumed, output)
                    self.assertEqual(counts["checks"], [0, 3, 0][i])
                self.assertEqual(counts["git_calls"], 1)
                restored, counts = self.worker(job, "--cache", folder, self.first)
                self.assertEqual(restored, serialized[1])
                self.assertEqual(counts["checks"], 2)
                cold, counts = self.worker(job, "--cache", folder, self.first)
                self.assertEqual(cold, serialized[1])
                self.assertEqual(counts["checks"], 0)

    def test_job_switch(self):
        with TemporaryDirectory() as tmp:
            self.assertNotEqual(namespace("lines"), namespace("structure"))
            for job in ("lines", "structure", "lines"):
                data, work = one(self.root, self.first, job, Path(tmp))
                self.assertEqual(work["checks"], 3)
                self.assertEqual(data, reference(self.root, [self.first], job))
                data[0][1][1][0] = "altered"
                restored, work = one(self.root, self.first, job, Path(tmp))
                self.assertNotEqual(restored, data)
                self.assertEqual(work["checks"], 0)

    def test_reject_invalid_input(self):
        for value in ("--help", "HEAD~1", "not a revision", self.second[:10]):
            with self.assertRaises(ValueError):
                one(self.root, value, "structure")
        with self.assertRaises(ValueError):
            one(self.root, self.first, "unknown")


if __name__ == "__main__":
    unittest.main()
