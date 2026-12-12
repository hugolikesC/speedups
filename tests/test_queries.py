"""Test online cost accounting, call selection and failure boundaries."""
from itertools import accumulate, product
import unittest

from speedups import AdaptiveQuery, QueryCosts


class QueryTests(unittest.TestCase):
    def test_prefix_example(self):
        cells = (6, 1, 2, 7, 3)
        engine = AdaptiveQuery(
            direct=lambda q: sum(cells[q[0]:q[1]]),
            build=lambda: list(accumulate(cells, initial=0)),
            prepared=lambda prefix, q: prefix[q[1]] - prefix[q[0]],
            quote=lambda q: (q[1] - q[0], 1),
            build_cost=len(cells),
        )
        self.assertEqual(engine.query((0, 5)), 19)
        self.assertIsNone(engine.costs.built_at)
        self.assertEqual(engine.query((1, 4)), 10)
        self.assertEqual(engine.costs.built_at, 2)
        self.assertEqual(engine.query((2, 2)), 0)
        self.assertEqual(engine.costs, QueryCosts(3, 1, 2, 8, 8, 7, 11))
        engine.reset()
        self.assertEqual(engine.costs, QueryCosts(0, 0, None, 0, 5, 0, 0))

    def test_all_short_streams(self):
        choices = ((0, 0), (0, 1), (1, 0), (2, 1), (2, 6), (6, 2))
        for budget in (0, 1, 2, 5, 7):
            for stream in product(choices, repeat=3):
                callbacks = []
                engine = AdaptiveQuery(
                    lambda q: callbacks.append("direct") or q,
                    lambda: None,
                    lambda state, q: callbacks.append("ready") or q,
                    build_cost=budget, quote=lambda q: q,
                )
                raw, built = 0, budget
                for i, (d, p) in enumerate(stream, start=1):
                    self.assertEqual(engine.query((d, p)), (d, p))
                    self.assertEqual(len(callbacks), i)
                    raw, built = raw + d, min(raw + budget, built) + min(d, p)
                    self.assertEqual(engine.costs.optimum, min(raw, built))
                    if budget:
                        self.assertLessEqual(budget * engine.costs.online,
                                             (2 * budget - 1) * engine.costs.optimum)
                    else:
                        self.assertEqual(engine.costs.online, engine.costs.optimum)

    def test_failure_and_retry(self):
        attempts = []

        def prepared(state, q):
            attempts.append(state)
            if len(attempts) == 1:
                raise ValueError("failed")
            return q

        op = AdaptiveQuery(lambda q: q, object, prepared, quote=lambda q: (100, 1), build_cost=3)
        before = op.costs
        with self.assertRaises(ValueError):
            op.query(2)
        self.assertEqual(op.costs, before)
        self.assertEqual(op.query(2), 2)
        self.assertIsNot(attempts[0], attempts[1])
        self.assertEqual(op.query(3), 3)
        self.assertIs(attempts[1], attempts[2])
        self.assertEqual(op.costs.prepared_calls, 2)

    def test_validate_before_work(self):
        for bad in (1.5, -1, False):
            with self.assertRaises(ValueError):
                AdaptiveQuery(abs, object, abs, quote=lambda q: (1, 0), build_cost=bad)
            engine = AdaptiveQuery(abs, object, abs, quote=lambda q: (1, q), build_cost=3)
            with self.assertRaises(ValueError):
                engine.query(bad)
            self.assertEqual(engine.costs.requests, 0)

    def test_nonreentrant_callbacks(self):
        engine = AdaptiveQuery(lambda f: f(), object, lambda state, f: f(),
                               quote=lambda _: (1, 2), build_cost=1)
        with self.assertRaises(RuntimeError):
            engine.query(engine.reset)
        with self.assertRaises(RuntimeError):
            engine.query(lambda: engine.query(abs))
        self.assertEqual(engine.query(lambda: 6), 6)
        self.assertEqual(engine.costs.requests, 1)


if __name__ == "__main__":
    unittest.main()
