"""Deterministic cost and correctness probes for whole-job tuning."""
from collections import Counter
import gc
import unittest
import weakref

from speedups.accelerator import Accelerator
from speedups._tune import Decision, Tuned, _pick


class TuningTests(unittest.TestCase):
    def tune(self, alternatives, samples=(1, 2), *, base=lambda x: 100,
             group=None, verify=False, rounds=4, min_gain=10, max_loss=20):
        elapsed = 0
        self.calls = Counter()

        def measure(name, price):
            def job(x):
                nonlocal elapsed
                self.calls[name] += 1
                cost = price(x)
                if cost is NotImplemented:
                    return NotImplemented
                elapsed += cost
                return (abs(x),)
            return job

        methods = {name: measure(name, fn) for name, fn in alternatives.items()}
        return Tuned(measure("reference", base), methods, samples, clock=lambda: elapsed,
                     group=group, verify=verify, rounds=rounds, min_gain=min_gain,
                     max_loss=max_loss)

    def test_first_winner_and_real_decisions(self):
        job = self.tune({"small": lambda x: 90, "large": lambda x: 90})
        self.assertEqual(job.decisions, (Decision(None, "small"),))
        self.assertEqual(job.elapsed_ns, 2 * 5 * (100 + 90 + 90))
        self.assertEqual(len(job.timings), 6)
        self.assertEqual(job.timings[1].ns, (90, 90, 90, 90))
        self.assertEqual(job.name_for(10), "small")
        self.assertEqual(job(-5), (5,))
        self.assertEqual(self.calls["small"], 11)
        self.assertEqual(self.calls["reference"], 10)
        self.assertEqual(self.calls["large"], 10)

    def test_guard_applies_per_example_and_total(self):
        job = self.tune({"risk": lambda i: 121 if i == 1 else 1,
                         "near": lambda i: 91, "solid": lambda i: 90})
        self.assertEqual(job.name_for(1), "solid")
        self.assertEqual(self.tune({"a": lambda i: 91}).name_for(4), "reference")
        self.assertEqual(self.tune({"a": lambda i: 100}, min_gain=0).name_for(4),
                         "reference")
        self.assertEqual(self.tune({"a": lambda i: 120 if i == 1 else 1}).name_for(4), "a")
        self.assertEqual(_pick([{"reference": [3, 6], "fast": [2, 6]}], 11, 0), "fast")
        self.assertEqual(_pick([{"reference": [3, 6], "fast": [2, 6]}], 12, 0), "reference")

    def test_distinct_groups_and_future_fallback(self):
        job = self.tune({"left": lambda i: 1 if i < 2 else 240,
                         "right": lambda i: 200 if i < 2 else 3},
                        group=lambda i: {1: True, 2: 1}.get(i, None))
        self.assertEqual(job.name_for(1), "left")
        self.assertEqual(job.name_for(2), "right")
        self.assertEqual(job.name_for(3), "reference")
        self.assertEqual(job.apply(3), (3,))
        self.assertEqual(self.calls["reference"], 11)
        signed = self.tune({"fast": lambda i: 20}, (0,), group=lambda x: float(x))
        self.assertEqual(signed.name_for(-0.0), "reference")

    def test_declined_calibration_and_future_job(self):
        fn = lambda i: 1 if i != 2 else NotImplemented
        job = self.tune({"partial": fn})
        self.assertEqual(job.name_for(1), "reference")
        self.assertEqual(job.timings[-1].ns, ())
        job = self.tune({"partial": fn}, samples=(1,))
        self.assertEqual(job.name_for(2), "partial")
        self.assertEqual(job(2), (2,))
        self.assertEqual(self.calls["reference"], 6)

    def test_verify_every_selected_reply(self):
        job = self.tune({"fast": lambda i: 1}, verify=True)
        self.assertEqual(job(10), (10,))
        self.assertEqual(self.calls["reference"], 11)
        self.assertEqual(self.calls["fast"], 11)
        clock = iter((0, 0, 200, 200, 201, 201))
        wrong = Tuned(int, {"wrong": lambda x: int(x) if x != 5 else 6}, (1,),
                      group=None, rounds=1, verify=True, min_gain=10, max_loss=20,
                      clock=lambda: next(clock))
        with self.assertRaises(AssertionError):
            wrong(5)

    def test_bad_results_and_exceptions_remain_visible(self):
        engine = Accelerator()
        for answer in (True, 1.0, (1,), None, b"1"):
            with self.assertRaises(AssertionError):
                engine.tune(int, {"bad": lambda i: answer}, (1,))
        with self.assertRaises(AssertionError):
            engine.tune(lambda i: -0.0, {"bad": lambda i: 0.0}, (1,))
        for failure in (NotImplemented, 2):
            sequence = iter((1, failure))
            with self.assertRaises(AssertionError):
                engine.tune(int, {"bad": lambda i: next(sequence)}, (1,))
        with self.assertRaises(ZeroDivisionError):
            engine.tune(int, {"bad": lambda i: 1 // i}, (0,))
        with self.assertRaises(TypeError):
            engine.tune(list, {"bad": list}, ("a",))

    def test_invalid_settings(self):
        engine = Accelerator()
        for bad in ({"rounds": 0}, {"min_gain": 101}, {"max_loss": -1}, {"min_gain": -1}):
            with self.assertRaises(ValueError):
                engine.tune(abs, {"other": abs}, (1,), **bad)
        for bad in ({"rounds": 1.0}, {"min_gain": False}, {"max_loss": None}, {"group": 2}):
            with self.assertRaises(TypeError):
                engine.tune(abs, {"other": abs}, (1,), **bad)
        for methods in ({}, {"": abs}, {"reference": abs}):
            with self.assertRaises(ValueError):
                engine.tune(abs, methods, (1,))
        for methods in ((), {False: abs}, {"a": 0}):
            with self.assertRaises(TypeError):
                engine.tune(abs, methods, (1,))
        with self.assertRaises(ValueError):
            engine.tune(abs, {"a": abs}, iter(()))

    def test_samples_are_released_and_methods_copied(self):
        class Sample:
            pass

        example = Sample()
        ref = weakref.ref(example)
        choices = {"same": lambda s: 1}
        op = Accelerator().tune(lambda s: 1, choices, iter((example,)), rounds=1)
        del example
        choices.clear()
        gc.collect()
        self.assertIsNone(ref())
        self.assertEqual(op(Sample()), 1)

    def test_default_balances_positions_and_neighbors(self):
        from itertools import accumulate, permutations

        # A systematic first-position penalty must not favor a method.
        clock = iter(accumulate([0] + [0, 100, 0, 10, 0, 10] * 6 + [0]))
        picked = Tuned(abs, {"a": abs, "b": abs}, [7], group=None, rounds=None,
                       min_gain=10, max_loss=20, verify=True, clock=lambda: next(clock))
        self.assertEqual(picked.name_for(7), "reference")
        self.assertTrue(all(sorted(r.ns) == [10] * 4 + [100] * 2 for r in picked.timings))
        for width in range(2, 10):
            calls = []

            def record(i):
                def compute(value):
                    calls.append(i)
                    return value
                return compute

            methods = {str(i): record(i) for i in range(1, width)}
            Accelerator().tune(record(0), methods, (0,))
            del calls[:width]  # warm-up
            rows = [calls[i:i + width] for i in range(0, len(calls), width)]
            for column in zip(*rows):
                self.assertEqual(set(Counter(column).values()), {len(rows) // width})
            edges = Counter(pair for row in rows for pair in zip(row, row[1:]))
            self.assertEqual(set(edges), set(permutations(range(width), 2)))
            self.assertEqual(set(edges.values()), {len(rows) // width})

    def test_equal_group_labels_share_one_representative(self):
        samples = tuple(bytes(bytearray(256)) for _ in range(16))
        chosen = Accelerator().tune(len, {"alt": len}, samples, group=lambda x: x)
        self.assertEqual(len(chosen.decisions), 1)
        self.assertTrue(all(r.group is samples[0] for r in chosen.timings))

    def test_composed_stream(self):
        engine = Accelerator(verify=True)
        increment = lambda x: (x + 1) % 256
        process = engine.map(increment).bytes()
        op = engine.tune(lambda data: bytes(map(increment, data)), {"bytes": process},
                         (b"sample", bytes(range(256))), group=lambda data: len(data) >= 128)
        self.assertEqual(op(b"\xff\x00"), b"\x00\x01")
        self.assertEqual(op(b"\x00" * 500), b"\x01" * 500)


if __name__ == "__main__":
    unittest.main()
