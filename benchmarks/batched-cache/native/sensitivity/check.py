"""Small, synthetic tests. No benchmark code or native extension is used."""
from fractions import Fraction
import json
from pathlib import Path
from random import Random
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import sensitivity as s


def records(k, tag, seed, rng):
    cases = []
    methods = ["direct", "lru", "flat", "chain"]
    for name in s.APPS:
        rounds = []
        for _ in range(4):
            order = rng.sample(methods, len(methods))
            ns = {m: rng.randint(2, 999) for m in order}
            rounds.append(dict(order=order, ns=ns))
        cases.append(dict(name=name, rounds=rounds))
    rng.shuffle(cases)
    return dict(implementation="CPython", python=s.VERSIONS[tag], stage=f"apps-{k}",
                seed=seed, methods=methods, cases=cases)


def reference(runs, method):
    """Freshly sum the retained cases for each deletion using exact median()."""
    cells = {(run["seed"], case["name"], m):
             median(Fraction(r["ns"][m]) for r in case["rounds"])
             for run in runs for case in run["cases"] for m in ("lru", method)}

    def total(m, omitted):
        return sum(t for (_, name, key), t in cells.items() if key == m and name != omitted)

    def ratio(omitted):
        return total("lru", omitted) / total(method, omitted)

    leave = [(ratio(name), name) for name in s.APPS]
    wins = sum(all(cells[seed, name, "lru"] > cells[seed, name, method]
                   for seed in s.SEEDS) for name in s.APPS)
    return ratio(None), min(leave), max(leave, key=lambda x: x[0]), wins


class Check(unittest.TestCase):
    def test_leverage_and_strict_wins(self):
        pair = [{name: dict(lru=10, flat=11) for name in s.APPS} for _ in s.SEEDS]
        a, b, c = s.APPS[:3]
        for row, flat in zip(pair, (9, 10)):
            row[a] = dict(lru=1000, flat=1)
            row[b] = dict(lru=10, flat=flat)  # One win and a tie.
        pair[0][c]["flat"] = 1                # Paired sum wins, second seed loses.
        full, (lo, name), high, wins = s.compare(pair, "flat")
        self.assertEqual((full, lo, name, wins), (Fraction(2220, 231), Fraction(220, 229), a, 1))
        self.assertEqual(high, (Fraction(2200, 209), s.APPS[3]))

    def test_ties_and_exact_medians(self):
        large = 2**60
        self.assertEqual(s.twice_median([large, large + 1, 1, 2 * large]), 2 * large + 1)
        self.assertEqual(s.twice_median([9, 1, 3]), 6)
        for bad in ([], [1, True], [3.5], [0], [-1]):
            with self.assertRaises(ValueError):
                s.twice_median(bad)
        row = {name: dict(lru=large, chain=large) for name in s.APPS}
        self.assertEqual(s.compare([row, row], "chain"),
                         (1, (1, s.APPS[0]), (1, s.APPS[0]), 0))

    def test_complete_series_and_cli(self):
        rng = Random(928)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for tag in s.VERSIONS:
                for k in s.CAPACITIES:
                    runs = [records(k, tag, seed, rng) for seed in s.SEEDS]
                    for run in runs:
                        path = folder / f"apps-{k}-{tag}-{run['seed']}.json"
                        path.write_text(json.dumps(run), encoding="utf-8")
                    pair = [s.read(folder, k, tag, seed) for seed in s.SEEDS]
                    for method in s.METHODS:
                        self.assertEqual(s.compare(pair, method), reference(runs, method))
            (folder / "source-16-310-131047.json").write_text("ignored", encoding="utf-8")
            cmd = [sys.executable, "-B", str(Path(s.__file__)), tmp]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.assertEqual(len(result.stdout.splitlines()), 14)
            self.assertEqual(result.stdout, s.report(folder) + "\n")
            run["cases"][0] = run["cases"][1]
            path.write_text(json.dumps(run), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                s.report(folder)
            path.unlink()
            failure = subprocess.run(cmd, capture_output=True, text=True)
            self.assertNotEqual(failure.returncode, 0)
            self.assertEqual(failure.stdout, "")


if __name__ == "__main__":
    unittest.main()
