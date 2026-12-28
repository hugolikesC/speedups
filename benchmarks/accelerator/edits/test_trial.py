"""Offline smoke and tamper checks using a temporary lock, tiny streams and artificial clocks."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import permutations
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial as t
import tables


class ArtificialClock:
    def __init__(self):
        self.i = self.value = 0

    def __call__(self):
        self.i += 1
        self.value += 1 + (37 * self.i) % 101
        return self.value


class DriverTests(unittest.TestCase):
    def test_design(self):
        for name in t.scenarios.TASKS:
            for seed in t.scenarios.SEEDS:
                warm, *order = t.schedule(f"{name}/{seed}")
                self.assertEqual(sorted(warm), sorted(t.METHODS))
                for row in order:
                    self.assertEqual(sorted(row), sorted(t.METHODS))
                self.assertEqual(len(order), len(t.METHODS))
                for column in zip(*order):
                    self.assertEqual(sorted(column), sorted(t.METHODS))
                pairs = Counter(pair for row in order for pair in zip(row, row[1:]))
                self.assertEqual(pairs, Counter(permutations(t.METHODS, 2)))
                initial, frames = t.scenarios.stream(name, seed, small=True)
                docs = t.scenarios.snapshots(initial, frames)
                self.assertEqual(docs[8], docs[6])
                self.assertEqual(docs[11], docs[9])
                self.assertEqual(docs[15], docs[14])
                if name in ("manifest", "monitor", "peak"):
                    self.assertEqual(docs[10], ())

    def test_block_editor(self):
        rng = Random(151)
        values = ()
        editor = t.controls.Blocks(values, lambda x: (x,), tuple.__add__, ())
        self.assertEqual(editor.answer, values)
        for _ in range(500):
            frame = []
            for _ in range(rng.randrange(1, 5)):
                a = rng.choice((0, len(values), rng.randrange(len(values) + 1)))
                b = min(len(values), a + rng.choice((0, 1, 31, 32, 63, 64, 65, 127)))
                data = tuple(rng.randrange(100) for _ in range(rng.choice((0, 1, 31, 32, 63, 64, 65))))
                if len(values) > 500:
                    a, b = 0, 270
                frame.append((a, b, data))
                values = values[:a] + data + values[b:]
            self.assertEqual(editor.update(frame), values)
            self.assertTrue(all(32 <= len(p) <= 64 for p in editor.parts) or len(editor.parts) <= 1)

    def test_observation_types_and_medians(self):
        for actual, expected in (([False], [0]), ([(0, True)], [(0, 1)]), ([bytearray()], [b""])):
            with self.assertRaises(ValueError):
                t.exact(actual, expected)
        job = {"ns": {"Full": [[1000000, 5000], *([i, 1] for i in (1, 3, 6, 4, 9, 7))]}}
        self.assertEqual(tables.twice(job, "Full"), 10)
        self.assertEqual(tables.twice(job, "Full", 1), 2)

    def test_artificial_cli(self):
        real_conduct = t.conduct
        with (TemporaryDirectory() as directory,
              patch.object(t, "LOCK", Path(directory) / "sources.json"),
              patch.object(t, "ROOT", t.FROZEN),
              patch.object(t, "conduct", lambda action: real_conduct(action, small=True)),
              patch.object(t, "tick", side_effect=AssertionError),
              redirect_stdout(StringIO())):
            t.main(["--freeze"])
            t.main(["--check"])
            with self.assertRaises(ValueError):
                t.main(["--freeze"])
            paths, records = [], []
            for release in ("3.13.0", "3.15.0"):
                path = Path(directory) / (release + ".json")
                env = dict(python=release, os="synthetic", machine="mock", hash_seed=t.HASH_SEED)
                with patch.object(t, "environment", lambda: env), patch.object(t, "tick", ArtificialClock()):
                    t.main(["--measure", "--out", str(path)])
                    with self.assertRaises(ValueError):
                        t.main(["--measure", "--out", str(path)])
                paths.append(str(path))
                records.append(t.read(path))
            t.main(["--verify", *paths])
            t.main(["--replay", *paths])
            lines = tables.render(records)
            for label in (*t.METHODS, *t.scenarios.TASKS):
                self.assertIn(label, lines)
            with self.assertRaises(ValueError):
                tables.render(records * 2)
            for field in ("schedule", "first", "coverage", "boolean", "work", "fingerprint", "pin"):
                wrong = deepcopy(records[0])
                first = wrong["sequence"][0]
                row = wrong["jobs"][first]
                if field == "schedule":
                    row["order"][1].reverse()
                elif field == "first":
                    row["ns"]["Full"][0] = [10, 11]
                elif field == "coverage":
                    del wrong["jobs"][first]
                elif field == "boolean":
                    row["ns"]["Blocks"][3] = [True, True]
                elif field == "work":
                    row["work"]["Snapshots"]["merges"] += 1
                elif field == "fingerprint":
                    row["input"]["replies"] = "0" * 64
                else:
                    wrong["manifest"] = "fake"
                with self.assertRaises(ValueError, msg=field):
                    t.verify(wrong)
            bad = Path(paths[0])
            bad.write_bytes(bad.read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                t.read(bad)


if __name__ == "__main__":
    unittest.main()
