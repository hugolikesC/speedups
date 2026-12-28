"""Tiny synthetic checks of schedules, dispatchers, both backends and record integrity."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import permutations
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import study as s
sys.path.insert(0, str(HERE))  # The parent study also has a tables.py.
import tables


class FakeClock:
    def __init__(self):
        self.i = self.now = 0

    def __call__(self):
        self.i += 1
        self.now += 1 + (self.i * 37 % 101)
        return self.now


class Checks(unittest.TestCase):
    def test_order(self):
        self.assertEqual(len(s.cases()), 14)
        self.assertEqual(len(s.METHODS), 10)
        for key in s.cases():
            warm, *rounds = s.schedule(key)
            self.assertEqual(len(rounds), 10)
            for order in (warm, *rounds, *zip(*rounds)):
                self.assertCountEqual(order, s.METHODS)
            found = Counter(pair for row in rounds for pair in zip(row, row[1:]))
            self.assertEqual(found, Counter(permutations(s.METHODS, 2)))

    def test_exact_decisions(self):
        # Ratios 4/5 and 9/5. GM = 6/5, floor = 4/5, sum = 13/10.
        self.assertTrue(all(tables.gates([("a", 4, 5), ("b", 9, 5)]).values()))
        self.assertFalse(tables.gates([("a", 8, 10), ("b", 9, 5)])["sum"])
        scale = 10 ** 25
        self.assertFalse(tables.gates([("a", 4, 5), ("b", 9*scale - 1, 5*scale)])["GM"])
        self.assertFalse(tables.gates([("a", 4*scale - 1, 5*scale), ("b", 100, 1)])["floor"])
        self.assertEqual(tables.twice({"ns": {"a": [[99999, 99]] + [[i, 1] for i in range(1, 11)]}},
                                      "a"), 11)

    def test_simulation(self):
        stream = s.prior.scenarios.stream
        with (TemporaryDirectory() as folder, redirect_stdout(StringIO()),
              patch.object(s, "LOCK", Path(folder) / "sources.json"),
              patch.object(s, "SEEDS", (7, 19)),
              patch.object(s.prior.scenarios, "stream", lambda label, seed: stream(label, seed, small=True)),
              patch.object(s, "tick", side_effect=AssertionError)):
            binary = s.fastedits.build(Path(folder) / "lib")
            with patch.object(s.fastedits, "build", return_value=binary):
                s.main(["--freeze"])
                s.main(["--check"])
                with self.assertRaises(ValueError):
                    s.main(["--freeze"])
                paths, records = [], []
                for version in ("3.13.0", "3.15.0"):
                    path = Path(folder) / (version + ".json")
                    env = dict(python=version, os="sample", machine="fake", hash_seed=s.prior.HASH_SEED)
                    clock = FakeClock()
                    with patch.object(s.prior, "environment", lambda: env), patch.object(s, "tick", clock):
                        s.main(["--measure", "--out", str(path)])
                        with self.assertRaises(ValueError):
                            s.main(["--measure", "--out", str(path)])
                    self.assertEqual(clock.i, 14 * 11 * 10 * 3)
                    paths.append(str(path))
                    records.append(s.prior.read(path))
                s.main(["--verify", *paths])
                s.main(["--replay", *paths])
                body = tables.render(records[::-1])
                for label in (*s.METHODS, *s.cases()):
                    self.assertIn(label, body)
                with self.assertRaises(ValueError):
                    tables.render(records[:1] * 2)
                for mutation in ("binary", "manifest", "order", "count", "digest", "bool", "coverage"):
                    record = deepcopy(records[0])
                    row = record["jobs"][record["sequence"][0]]
                    if mutation in ("binary", "manifest"):
                        record[mutation] = "?"
                    elif mutation == "order":
                        row["order"][2].reverse()
                    elif mutation == "count":
                        row["work"]["PythonEdits"]["merges"] += 1
                    elif mutation == "digest":
                        row["replies"] = "0" * 64
                    elif mutation == "bool":
                        row["ns"]["NativeSnapshots"][1] = [True, True]
                    else:
                        del row["ns"]["Snapshots"]
                    with self.assertRaises(ValueError):
                        s.verify(record)
                path = Path(paths[0])
                path.write_bytes(path.read_bytes() + b"\n")
                with self.assertRaises(ValueError):
                    s.prior.read(path)


if __name__ == "__main__":
    unittest.main()
