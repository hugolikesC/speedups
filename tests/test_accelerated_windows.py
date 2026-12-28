"""Exercise shifted snapshots, checked native loops and mixed live edits."""
from operator import add
import os
from random import Random
from struct import pack
from tempfile import TemporaryDirectory
import unittest

from speedups.accelerator import Accelerator


def fingerprint(value):
    if type(value) is tuple:
        return tuple, tuple(map(fingerprint, value))
    if type(value) is float:
        return float, pack(">d", value)
    if type(value) is complex:
        return complex, pack(">dd", value.real, value.imag)
    return type(value), value


class Windows:
    def test_shift_both_ways_and_sparse_changes(self):
        rows = tuple((i, "part" + str(i)) for i in range(2048))
        engine = self.engine(capacity=0, verify=True)
        job = engine.edits(lambda row: row[0], add, 0)
        self.assertEqual(job.backend, self.backend)
        answer = job.apply(rows)
        for k in (1, 3, 23, 135):
            count = job.stats.projected
            shifted = rows[k:] + rows[:k] + ((-1, "extra"),)
            copied = tuple((int(str(n)), label.encode().decode()) for n, label in shifted)
            self.assertEqual(job.apply(copied), answer - 1)
            self.assertEqual(job.apply(rows), answer)
            self.assertEqual(job.stats.projected - count, 2 * k + 1)
        more = list(rows)
        for index in (5, 767, 2047):
            more[index] = (10000, "new")
        count = job.stats.projected
        self.assertEqual(job.apply(tuple(more)), sum(x for x, _ in more))
        self.assertEqual(job.stats.projected - count, 3)

    def test_false_alignment_and_interior_validation(self):
        class Pretend(int):
            def __eq__(self, other):
                raise AssertionError("unexpected subclass comparison")

        old = tuple((i % 7, i % 3) for i in range(1024))
        job = self.engine(capacity=32).edits(lambda x: x[0], add, 0)
        answer = job.apply(old)
        changed = list(old[3:] + old[:3])
        changed[400] = (Pretend(old[403][0]), 1)
        stats = job.stats
        with self.assertRaises(TypeError):
            job.apply(tuple(changed))
        self.assertEqual(job.stats, stats)
        self.assertEqual(job.batch(()), answer)
        changed[400] = (200, 1)
        self.assertEqual(job.apply(tuple(changed)), answer - old[403][0] + 200)

    def test_failed_callbacks_and_mixed_types(self):
        def project(x):
            if type(x) is int and x in (99, 100):
                if x == 99:
                    return []
                raise StopIteration
            return (x,)

        values = (0, False, 0., -0., 1, True, None, b"x", "x", (3, True), complex(-0., 0.))
        job = self.engine(capacity=500).edits(project, add, ())
        rows = values * 12
        self.assertEqual(fingerprint(job.apply(rows)), fingerprint(rows))
        self.assertEqual(job.stats.projected, len(values))
        stats = job.stats
        for bad, error in ((99, TypeError), (100, RuntimeError)):
            with self.assertRaises(error):
                job.batch(((2, 3, (67,)), (90, 102, (bad,))))
            self.assertEqual(job.stats, stats)
        self.assertEqual(fingerprint(job.batch(())), fingerprint(rows))
        self.assertEqual(job.stats.projected, stats.projected)

    def test_mixed_snapshot_and_splice(self):
        rng = Random(4881)
        for cap in (0, 11, 64, 4096):
            job = self.engine(capacity=cap, verify=True).edits(lambda i: bytes((i,)), add, b"")
            rows = tuple(rng.randrange(120) for _ in range(160))
            self.assertEqual(job.apply(rows), bytes(rows))
            for step in range(240):
                start = rng.randrange(len(rows) + 1)
                end = min(len(rows), start + rng.randrange(14))
                new = tuple(rng.randrange(120) for _ in range(rng.randrange(11)))
                rows = rows[:start] + new + rows[end:]
                actual = job.edit(start, end, new) if step % 3 else job.apply(rows)
                self.assertEqual(actual, bytes(rows))
                stats = job.stats
                self.assertLessEqual(stats.entries, cap)
                self.assertEqual(stats.direct_items, stats.projected + stats.hits + stats.reused)


class PortableWindows(Windows, unittest.TestCase):
    engine = Accelerator
    backend = "python"


@unittest.skipUnless(os.environ.get("SPEEDUPS_BUILD_FASTEDITS") == "1", "optional C extension")
class NativeWindows(Windows, unittest.TestCase):
    backend = "native"

    @classmethod
    def setUpClass(cls):
        from speedups.fastedits import build
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.path = build(directory.name)

    def engine(self, **settings):
        return Accelerator.from_native(edit_path=self.path, **settings)


if __name__ == "__main__":
    unittest.main()
