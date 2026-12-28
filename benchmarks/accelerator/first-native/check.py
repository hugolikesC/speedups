"""Offline protocol checks with manufactured durations only."""
from copy import deepcopy
from itertools import count
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as p
import tables as t
from protocol import o, s


def synthetic(tag):
    orders = p.schedule(tag)
    # Medians for D/S/O/P/N are 300, 600, 900, 1200 and 1500.
    return dict(orders=orders, errors={}, ns=[
        [(1 + p.ARMS.index(a)) * value for a in order]
        for order, value in zip(orders, (500, 200, 300, 100, 400))])


def sample(pin, python):
    native = dict(build=300, load=100, size=17, sha256="f" * 64)
    host = dict(python=python, machine="mock", os="Linux", hash_seed=p.HASH_SEED)
    return dict(lock=s.fingerprint(pin), runtime=host,
                setup={"P": 50, "N": native, "O": dict(native)},
                jobs={tag: synthetic(tag) for tag in p.tags()})


class Checks(unittest.TestCase):
    def test_schedules(self):
        for tag in p.tags():
            rows = p.schedule(tag)
            self.assertEqual(len(rows), 5)
            self.assertTrue(all(set(row) == set(p.ARMS) for row in [*rows, *zip(*rows)]))

    def test_observations(self):
        payload = (), (((), (3, 1, 3)),)
        meta = {"input": o.stamp(payload)}

        def good(data):
            return (data[1][0][1],)

        def wrong(data):
            return ((3, True, 3),)

        def fail(data):
            raise ArithmeticError

        methods = dict(D=good, S=wrong, O=fail, P=good, N=good)
        tag = next(p.tags())
        row = p.trial(tag, methods, payload, good(payload), meta, count(0, 15).__next__)
        p.validate_trial(tag, row)
        self.assertEqual(len(row["errors"]), 10)
        self.assertEqual(row["errors"]["0S"], "answer.Invalid")
        self.assertEqual(row["errors"]["3O"], "call.ArithmeticError")
        for stat in t.STATS:
            self.assertEqual(t.costs(row, stat),
                             {"D": 15, "S": None, "O": None, "P": 15, "N": 15, "B": None})
        with self.assertRaises(o.Invalid):
            p.observation(good, payload, good(payload), meta["input"], lambda: 3)

    def test_first_vs_median(self):
        tag = next(p.tags())
        row = synthetic(tag)
        self.assertEqual(t.costs(row, "first")["N"], 2500)
        self.assertEqual(t.costs(row, "median")["N"], 1500)
        row["errors"]["1D"] = "call.TypeError"
        row["ns"][1][row["orders"][1].index("D")] = None
        p.validate_trial(tag, row)
        self.assertEqual(t.costs(row, "first")["B"], 500)
        self.assertIsNone(t.costs(row, "median")["B"])
        self.assertEqual(t.costs(row, "median")["S"], 600)

    def test_exact_costs(self):
        pairs = [(31, 20), (30, 20), (2, 2), (1, 6)]
        self.assertEqual(t.aggregate(pairs)[:4], [4, 64, 48, "1.33333"])
        self.assertEqual(t.aggregate(pairs)[-1], "2/1/1")
        self.assertEqual(t.projected(pairs, 10, 3),
                         [4, 64, 48, "1.33333", "1.10345", "1.04918", 1, 0])
        self.assertEqual(t.projected([], 1, 2), [0] + [None]*7)
        self.assertEqual(t.aggregate([]), [0] + [None]*7)

    def test_record_and_report(self):
        pin = p.locked(regenerate=False)
        a, b = sample(pin, "3.13.1"), sample(pin, "3.15.2")
        p.pair([a, b], pin)
        with self.assertRaises(o.Invalid):
            p.pair([b, a], pin)
        tag = next(p.tags())
        for mutate in (lambda r: r.update(lock="0"*64),
                       lambda r: r["runtime"].update(hash_seed="0"),
                       lambda r: r["setup"]["N"].update(build=0),
                       lambda r: r["jobs"].pop(tag),
                       lambda r: r["jobs"][tag]["ns"][0].__setitem__(0, True),
                       lambda r: r["jobs"][tag]["orders"].reverse(),
                       lambda r: r["jobs"][tag]["errors"].update({"3D": "call.KeyError"})):
            copy = deepcopy(a)
            mutate(copy)
            with self.assertRaises(o.Invalid):
                p.validate(copy, pin)
        row = b["jobs"][tag]
        row["errors"]["0N"] = "answer.Invalid"
        row["ns"][0][row["orders"][0].index("N")] = None
        data = "\n".join(t.report([a, b], pin))
        self.assertIn("answer.Invalid", data)
        self.assertIn("197 | 98500 | 492500", data)
        self.assertIn("0/98", data)
        self.assertLess(len(data.encode()), 3_600_000)


if __name__ == "__main__":
    unittest.main()
