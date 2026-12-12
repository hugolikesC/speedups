"""Run from labs/tools with python3 -B -m unittest mockbench.test_mockbench."""
from dataclasses import FrozenInstanceError
from threading import Barrier
from unittest import TestCase
from unittest.mock import patch

from . import MockTools, Request, Result, Stats, expected, latency_ms, parallel, sequential, workloads


class Fixtures(TestCase):
    def test_inputs_and_delays(self):
        specs = {"empty": (0, 0, 0, 0), "unique": (12, 12, 50, 50),
                 "mixed": (16, 9, 65, 38), "repeated": (20, 4, 80, 16),
                 "skewed": (7, 7, 30, 30)}
        self.assertEqual(set(workloads()), set(specs))
        for name, requests in workloads().items():
            self.assertIsInstance(requests, tuple)
            self.assertEqual(requests, workloads()[name])
            self.assertEqual((len(requests), len(set(requests)),
                              sum(map(latency_ms, requests)), sum(map(latency_ms, set(requests)))),
                             specs[name])
        repeated = workloads()["repeated"]
        self.assertEqual(repeated[0], repeated[4])
        self.assertIsNot(repeated[0], repeated[4])
        with self.assertRaises(FrozenInstanceError):
            repeated[0].key = 5
        results = expected(workloads()["unique"][:3])
        self.assertEqual(results, (Result("lookup", 0, "row-0000"), Result("count", 0, "11"),
                                   Result("render", 0, "<row>0</row>")))
        with self.assertRaises(FrozenInstanceError):
            results[0].value = "changed"

    def test_baseline_counts_and_order(self):
        for requests in workloads().values():
            for runner in (sequential, parallel):
                tools = MockTools(scale=0)
                self.assertEqual(runner(iter(requests), tools), expected(requests))
                stats = tools.stats()
                self.assertEqual(stats, Stats(len(requests), stats.peak_active, 0))
                self.assertLessEqual(stats.peak_active, min(len(requests), 4))
                self.assertGreaterEqual(stats.peak_active, int(bool(requests)))

    @patch(f"{__package__}.sleep")
    def test_delay_accounting(self, sleeper):
        requests = workloads()["skewed"]
        tools = MockTools(scale=2)
        self.assertEqual(sequential(requests, tools), expected(requests))
        self.assertEqual([call.args[0] for call in sleeper.call_args_list],
                         [t / 1000 for t in (6, 6, 6, 6, 10, 10, 16)])
        self.assertEqual(tools.stats(), Stats(7, 1, 60))
        sleeper.reset_mock()
        sequential(requests, MockTools(scale=0))
        sleeper.assert_not_called()

    def test_actual_parallelism(self):
        # A barrier proves overlap without relying on a speed threshold.
        barrier = Barrier(3, timeout=1)

        class Simultaneous(MockTools):
            def _delay(self, ms):
                barrier.wait()

        tools = Simultaneous(scale=0.5)
        requests = workloads()["unique"][:6]
        self.assertEqual(parallel(requests, tools, workers=3), expected(requests))
        self.assertEqual(tools.stats(), Stats(6, 3, 12.5))

    def test_invalid(self):
        for bad in (-1, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                MockTools(scale=bad)
        for bad in (False, 0, 2.5):
            with self.assertRaises(ValueError):
                parallel((), MockTools(), bad)
        for tool, key in (("lookup", -1), ("fake", 4), ("render", True)):
            with self.assertRaises(ValueError):
                Request(tool, key)
