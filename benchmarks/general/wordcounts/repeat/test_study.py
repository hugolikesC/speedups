"""Schedule, aggregation and malformed recording checks. Uses no live clocks."""
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study as q


class TestRepeat(unittest.TestCase):
    def fixture(self):
        env = dict(os="Darwin", machine="arm64", python="3.13.18", hash_seed="280173")
        return dict(manifest="lock", inputs=q.t.digest({}), runtime=env, index=1,
                    schedule=q.schedule(1), ns={
                        m: [[1, 1]] + [[v + j, v//2] for j in range(12)]
                        for m, v in zip(q.METHODS, [20, 30, 50, 24, 13, 11])})

    def test_schedules(self):
        variants = [q.schedule(i) for i in range(1, 9)]
        self.assertEqual(len(set(map(q.t.digest, variants))), 8)
        self.assertEqual(variants[1], q.schedule(2))
        for n in (0, 9, True):
            self.assertRaises(ValueError, q.schedule, n)

    def test_costs(self):
        record = self.fixture()
        self.assertEqual(q.costs(record, 0), ("Direct", Fraction(51, 2),
                                              Fraction(37, 2), Fraction(33, 2)))
        self.assertEqual(q.costs(record, 1), ("Direct", 10, 6, 5))
        self.assertIs(q.validate(record, "lock", {}, 1, "3.13"), record)
        for edit in (lambda r: r["ns"]["Direct"].pop(),
                     lambda r: r["ns"]["Split"][9].reverse(),
                     lambda r: r["schedule"][4].reverse(),
                     lambda r: r.update(index=True),
                     lambda r: r["runtime"].update(python="3.15.0"),
                     lambda r: r["ns"]["Split"][6].__setitem__(1, True),
                     lambda r: r.update(inputs="wrong")):
            changed = deepcopy(record)
            edit(changed)
            self.assertRaises(ValueError, q.validate, changed, "lock", {}, 1, "3.13")

    def test_whole_stream(self):
        info, docs, expected = q.t.reference()
        self.assertEqual(info["snapshots"], len(expected))
        values = iter(range(30))
        rows = q.exercise(q.checked(), docs, expected, [q.METHODS], lambda: next(values))
        self.assertEqual(rows, {k: [[2, 1]] for k in q.METHODS})
        ranking = q.checked().from_first(docs[0], q.t.h.K)
        self.assertEqual(q.t.digest([w.hex() for w in ranking.vocabulary]), info["vocabulary"])
        self.assertEqual(ranking.apply(docs[0]), expected[0])


if __name__ == "__main__":
    unittest.main()
