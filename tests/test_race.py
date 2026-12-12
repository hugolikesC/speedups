import unittest
from importlib import import_module
from itertools import product
from unittest.mock import patch

from speedups import RaceResult, WorkLimitExceeded, race, timed_race


def finish(steps, answer=17):
    for _ in range(steps - 1):
        yield
    return answer


class ShareTests(unittest.TestCase):
    def test_exact_schedule_and_bounds(self):
        for weights in ((1, 1, 1), (9, 1, 2), (2, 3, 1)):
            for quantum in (1, 3):
                allotments = [quantum * w for w in weights]
                for ns in product(range(1, 9), repeat=3):
                    candidates = {str(i): (lambda n=n: finish(n)) for i, n in enumerate(ns)}
                    result = race(candidates, weights=dict(zip(candidates, weights)),
                                  quantum=quantum)
                    # Predict the finishing position if no other task stopped
                    # the schedule. Whichever position is earliest must win.
                    positions = []
                    for i, (n, share) in enumerate(zip(ns, allotments)):
                        rounds, remainder = divmod(n - 1, share)
                        position = rounds * sum(allotments) + sum(allotments[:i]) + remainder + 1
                        positions.append(position)
                        self.assertLessEqual(result.total * weights[i],
                                             n * sum(weights) + sum(allotments[:i]) * weights[i])
                    self.assertEqual(result.value, 17)
                    self.assertEqual(result.total, min(positions))
                    self.assertEqual(int(result.winner), positions.index(min(positions)))

    def test_long_turn_bound_includes_its_head_start(self):
        for k in (2, 3, 4):
            for quantum in (1, 5, 10):
                for weight in (1, 3):
                    entries = {str(i): lambda: finish(200) for i in range(k - 1)}
                    entries["last"] = lambda: finish(1)
                    result = race(entries, weights=dict.fromkeys(entries, weight),
                                  quantum=quantum)
                    self.assertEqual(result.winner, "last")
                    self.assertEqual(result.total, k + (k - 1) * (quantum * weight - 1))

    def test_rejects_suspended_and_exhausted_before_adoption(self):
        it = finish(2)
        next(it)
        with self.assertRaisesRegex(ValueError, "fresh generator"):
            race({"active": lambda: it})
        with self.assertRaises(StopIteration) as end:
            next(it)
        self.assertEqual(end.exception.value, 17)
        with self.assertRaisesRegex(ValueError, "fresh generator"):
            race({"finished": lambda: it})

    def test_empty_and_zero_budget(self):
        with self.assertRaises(ValueError):
            race({})
        with self.assertRaises(WorkLimitExceeded) as err:
            race({"x": self.fail}, limit=0)
        self.assertEqual(err.exception.counts, (("x", 0),))

    def test_lazy_and_return_none(self):
        self.assertEqual(race({"x": lambda: finish(2, None), "y": self.fail}, quantum=5),
                         RaceResult("x", None, (("x", 2), ("y", 0))))

    def test_cutoff_and_interruption(self):
        events = []

        def blocked():
            try:
                while True:
                    events.append("tick")
                    yield
            finally:
                events.append("closed")

        entries = {"busy": blocked, "ready": lambda: finish(3)}
        result = race(entries, limit=6)
        self.assertEqual(result, RaceResult("ready", 17, (("busy", 3), ("ready", 3))))
        self.assertEqual(events, ["tick"] * 3 + ["closed"])
        events.clear()
        with self.assertRaises(WorkLimitExceeded) as err:
            race(entries, limit=5)
        self.assertEqual(err.exception.counts, (("busy", 3), ("ready", 2)))
        self.assertEqual(events, ["tick"] * 3 + ["closed"])

    def test_closes_after_failure(self):
        closed = []

        def slow():
            try:
                yield
                yield
            finally:
                closed.append(True)

        def broken():
            raise LookupError("failed")
            yield

        with self.assertRaisesRegex(LookupError, "failed"):
            race({"x": slow, "y": broken})
        self.assertEqual(closed, [True])

    def test_factory_cannot_end_a_parent_iterator(self):
        def bad():
            raise StopIteration("broken factory")

        async def invalid():
            return 5

        for run in (race, timed_race):
            with self.assertRaisesRegex(RuntimeError, "factory raised StopIteration"):
                list(map(run, [{"bad": bad}]))
            with self.assertRaises(TypeError):
                run({"bad": invalid})

    def test_timed_prefers_cheaper_turns(self):
        with patch.object(import_module("speedups.race"), "perf_counter_ns",
                   side_effect=[0, 100, 100, 105, 105, 110, 110, 113]):
            result = timed_race({"a": lambda: finish(2), "b": lambda: finish(3)})
        self.assertEqual(result.winner, "b")
        self.assertEqual(dict(result.counts), {"a": 1, "b": 3})
        self.assertEqual(dict(result.charged_ns), {"a": 100, "b": 13})
        self.assertEqual(dict(result.largest_turn_ns), {"a": 100, "b": 5})

    def test_timed_equal_clock_ties_weights_and_quantum(self):
        with patch.object(import_module("speedups.race"), "perf_counter_ns", return_value=100):
            entries = {"a": lambda: finish(8), "b": lambda: finish(4)}
            result = timed_race(entries, weights={"a": 3}, quantum=2)
            self.assertEqual(result.winner, "a")
            self.assertEqual(dict(result.counts), {"a": 8, "b": 2})
            self.assertEqual(dict(result.charged_ns), {"a": 4, "b": 1})
            with self.assertRaises(WorkLimitExceeded) as err:
                timed_race(entries, weights={"a": 3}, quantum=2, limit=9)
            self.assertEqual(dict(err.exception.counts), {"a": 7, "b": 2})

    def test_bad_parameters_and_tasks(self):
        entries = {"x": lambda: finish(10)}
        for kw in ({"quantum": 0}, {"quantum": True}, {"weights": {"x": -3}},
                   {"weights": {"x": False}}, {"weights": {"bad": 1}},
                   {"limit": False}, {"limit": -1}, {"limit": 2.0}):
            with self.assertRaises(ValueError):
                race(entries, **kw)
        with self.assertRaises(TypeError):
            race({"x": lambda: [1, 2]})
        with self.assertRaises(TypeError):
            race({"x": lambda: finish(1), "y": 100})
        same = finish(2)
        with self.assertRaises(ValueError):
            race({"x": lambda: same, "y": lambda: same})
        self.assertIsNone(same.gi_frame)


if __name__ == "__main__":
    unittest.main()
