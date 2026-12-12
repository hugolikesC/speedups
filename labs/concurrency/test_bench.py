"""Checks of timing, equal-work comparisons and missing-result handling."""
import asyncio
import unittest
from unittest.mock import patch

if __package__:
    from . import bench
    from .virtual import simulate
else:
    import bench
    from virtual import simulate


class BenchmarkTests(unittest.TestCase):
    def test_distinct_deadlines(self):
        async def trial():
            async def finish(delay):
                await asyncio.sleep(delay)
                return asyncio.get_running_loop().time()

            return await asyncio.gather(finish(.1), finish(.10000001), finish(.1))
        self.assertEqual(simulate(trial()), [.1, .10000001, .1])

    def test_timer_ties_and_cancellation(self):
        async def trial():
            loop = asyncio.get_running_loop()
            seen = []
            timers = []
            for i in range(64):
                timers.append(loop.call_at(.125, seen.append, i))
            timers[14].cancel()
            await asyncio.sleep(.25)
            return seen
        self.assertEqual(simulate(trial()), [i for i in range(64) if i != 14])

    def test_virtual_replay_and_outputs(self):
        for case in bench.VIRTUAL:
            one = bench.compare(case, 24, 17, 1, True)
            two = bench.compare(case, 24, 17, 2, True)
            self.assertEqual(one, two)
            for row in one:
                self.assertEqual(row["successful"], 24)
                self.assertEqual(row["time_basis"], "virtual")
                self.assertLessEqual(row["p95_batch_finish_seconds"], row["seconds"])
                self.assertGreaterEqual(row["attempts"], 24)
                self.assertEqual(row["throttled"], row["attempts"]-24)
                if row["policy"] in ("adaptive", "ramp") and case.ceiling is None:
                    self.assertEqual(row["throttled"], 0)

    def test_incomplete_batch_has_no_speed_ratio(self):
        case = next(c for c in bench.VIRTUAL if c.ceiling is not None)
        rows = bench.compare(case, 32, 17, 1, True, max_attempts=1)
        self.assertTrue(any(r["successful"] < 32 for r in rows))
        for row in rows:
            self.assertEqual(row["serial_ratio"] is None, row["successful"] < 32)

    def test_empty_lifecycle_reporting(self):
        result = asyncio.run(bench.setup_cost(3, 3))
        samples = result["seconds_per_pool_samples"]
        self.assertEqual(len(samples), 3)
        self.assertEqual(sorted(samples)[1], result["seconds_per_pool"])

    def test_even_wall_repeats_aggregate_p95_independently(self):
        def sample(_work):
            _work.close()
            seconds = next(series)
            return {"seconds": seconds, "successful": 1,
                    "p95_batch_finish_seconds": seconds * .9}

        count = len(bench.strategies(bench.WALL))
        series = iter([1.] * count + [3.] * count)
        with patch.object(bench.asyncio, "run", side_effect=sample):
            rows = bench.compare(bench.WALL, 1, 17, 2, False)
        for row in rows:
            self.assertEqual(row["seconds"], 2.)
            self.assertAlmostEqual(row["p95_batch_finish_seconds"], 1.8)


if __name__ == "__main__":
    unittest.main()
