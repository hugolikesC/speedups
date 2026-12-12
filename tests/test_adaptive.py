import random
import unittest
from unittest.mock import patch

from speedups import AdaptiveMap


class Collision:
    def __init__(self, value):
        self.value = value

    def __hash__(self):
        return 13

    def __eq__(self, other):
        return isinstance(other, Collision) and self.value == other.value


class AdaptiveTests(unittest.TestCase):
    def test_shapes_and_no_extra_evaluations(self):
        rng = random.Random(413)
        for n in (0, 1, 2, 3, 18, 63, 64, 65, 1200):
            for variants in (1, 2, 25, 129, 4096):
                rows = [rng.randrange(variants) for _ in range(n)]
                calls = []
                evaluate = AdaptiveMap(lambda x: calls.append(x) or x * 7)
                values = evaluate(x for x in rows)
                self.assertEqual(values, [x * 7 for x in rows])
                self.assertEqual(len(calls), evaluate.last.evaluations)
                self.assertEqual(evaluate.last.avoided, n - len(calls))
                self.assertLessEqual(len(calls), n)
                self.assertEqual(list(dict.fromkeys(calls)), list(dict.fromkeys(rows)))

    def test_plans_are_equivalent(self):
        rows = [Collision(i % 27) for i in range(260)]
        for end, strategy in ((1010, "direct"), (2_000_000, "reuse")):
            with patch("speedups.adaptive.perf_counter_ns", side_effect=[0, 1000, end]):
                evaluate = AdaptiveMap(lambda x: x.value)
                self.assertEqual(evaluate(rows), [x.value for x in rows])
            self.assertEqual(evaluate.last.strategy, strategy)
            if strategy == "reuse":
                self.assertEqual(evaluate.last.evaluations, 27)

    def test_explicit_keys_and_missing_values(self):
        rows = [{"sku": x, "version": v} for x in range(4) for v in range(3)] * 12
        job = AdaptiveMap(lambda d: (d["sku"], d["version"]) if d["sku"] else None,
                          key=lambda d: (d["sku"], d["version"]))
        self.assertEqual(job(rows), [(x, v) if x else None for x in range(4) for v in range(3)] * 12)
        typed = AdaptiveMap(lambda x: type(x).__name__, key=lambda x: (type(x), x))
        self.assertEqual(typed([1, 1.0, True]), ["int", "float", "bool"])
        with self.assertRaises(TypeError):
            AdaptiveMap(str)([{}, {}])

    def test_failures_do_not_survive_a_batch(self):
        log = []

        def read(x):
            log.append(x)
            if x == 3:
                raise RuntimeError("stop")
            return -x

        run = AdaptiveMap(read)
        with self.assertRaisesRegex(RuntimeError, "stop"):
            run([1, 1, 2, 3, 4])
        self.assertEqual(log, [1, 2, 3])
        self.assertEqual(run((1, 1, 2)), [-1, -1, -2])
        self.assertEqual(log, [1, 2, 3, 1, 2])

    def test_tail_reverses_a_misleading_prefix(self):
        values = [7] * 64 + list(range(1000))
        with patch("speedups.adaptive.perf_counter_ns", side_effect=[0, 2400, 2999]):
            f = AdaptiveMap(abs)
            self.assertEqual(f(values), values)
        self.assertEqual(f.last.strategy, "direct")
        self.assertEqual(f.last.avoided, 63)

    def test_unseen_repeats_and_all_unique_tail(self):
        for n in (65, 512, 576, 577, 600, 8192):
            for last, strategy in ((None, "direct"), (7, "reuse")):
                rows = list(range(n))
                if last is not None:
                    rows[64:] = [last] * (n - 64)
                for key in (None, lambda x: (type(x), x)):
                    with self.subTest(n=n, strategy=strategy, explicit=key is not None):
                        with patch("speedups.adaptive.perf_counter_ns",
                                   side_effect=[0, 3000, 1_000_000]):
                            op = AdaptiveMap(lambda x: (x, x * x), key=key)
                            self.assertEqual(op(rows), [(x, x * x) for x in rows])
                        self.assertEqual(op.last.strategy, strategy)
                        self.assertEqual(op.last.evaluations, len(set(rows)))

    def test_probe_is_bounded_and_calls_no_extra_functions(self):
        reads, calls = [], []
        rows = list(range(20_000))
        with patch("speedups.adaptive.perf_counter_ns", side_effect=[0, 500, 900_000]):
            op = AdaptiveMap(lambda x: calls.append(x) or x, key=lambda x: reads.append(x) or x)
            self.assertEqual(op(rows), rows)
        self.assertEqual(calls, rows)
        self.assertEqual(len(reads), 64 + 512)
        self.assertEqual(len(set(reads)), len(reads))
        self.assertEqual(reads[-1], rows[-1])

    def test_callback_stop_iteration_cannot_truncate_the_batch(self):
        for n, failing, elapsed in ((5, 3, 0), (64, 63, 0), (150, 40, 420),
                                    (260, 210, 420), (2000, 180, 900_000)):
            def evaluate(x):
                if x == failing:
                    raise StopIteration("missing")
                return x

            op = AdaptiveMap(evaluate)
            rows = list(range(n))
            if n == 2000:
                rows[181:] = [4] * (n - 181)
            with patch("speedups.adaptive.perf_counter_ns", side_effect=[0, 400, elapsed]):
                with self.assertRaisesRegex(RuntimeError, "StopIteration"):
                    op(rows)
            self.assertEqual(op.last.inputs, 0)

    def test_nested_batches_cannot_end_silently(self):
        def stop_at_two(x):
            if x == 2:
                raise StopIteration("unexpected end")
            return x

        for batches, job in (
            ([[1], [2], [3]], AdaptiveMap(stop_at_two)),
            ([[1], [1, 2], [3]], AdaptiveMap(abs, key=stop_at_two)),
            ([[1], [1] * 64 + [2] + [1] * 64, [3]],
             AdaptiveMap(stop_at_two, key=lambda x: x)),
        ):
            with patch("speedups.adaptive.perf_counter_ns", side_effect=[0, 1000, 100000]):
                with self.assertRaisesRegex(RuntimeError, "StopIteration"):
                    list(map(job, batches))
            self.assertEqual(job.last.inputs, 1)

    def test_stream_keeps_work_bounded(self):
        seen = []

        def source():
            for i in range(50):
                seen.append(i)
                yield i % 5

        f = AdaptiveMap(lambda i: i + 2)
        out = f.stream(source(), batch_size=7)
        self.assertEqual(next(out), 2)
        self.assertEqual(len(seen), 7)
        self.assertEqual(list(out), [i % 5 + 2 for i in range(1, 50)])
        self.assertEqual(f.last.inputs, 1)
        self.assertEqual(list(f.stream([])), [])
        for bad in (0, -1, True, 0.5):
            with self.assertRaises(ValueError):
                list(f.stream([1], batch_size=bad))

    def test_strategy_changes_preserve_output(self):
        rows = list(range(70)) + [60] * 256 + list(range(11))
        for t in (500, 1000000):
            with patch("speedups.adaptive.perf_counter_ns", side_effect=[0, 500, t]):
                job = AdaptiveMap(lambda x: (x, x**2))
                self.assertEqual(job(rows), [(x, x**2) for x in rows])
        self.assertEqual(job.last.evaluations, 70)


if __name__ == "__main__":
    unittest.main()
