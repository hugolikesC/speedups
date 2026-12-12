"""Verify the workload and integer-tick oracle without timing assertions."""

import json
import unittest
from statistics import median

if __package__:
    from .lookup_bench import _trace, run_lookup
else:
    from lookup_bench import _trace, run_lookup


class LookupTests(unittest.TestCase):
    def test_trace_against_future_balances(self):
        size = 17
        for heavy in (False, True):
            events, expected, counts = _trace(179, size, 32, heavy)
            costs, finished, delays = [], [], []
            refunds = 0

            def free(t):
                return 8 * size - sum(costs[max(0, t - size + 1):])

            for now, action, arg, value in events:
                if action == "acquire":
                    self.assertEqual(now, len(costs))
                    self.assertGreaterEqual(free(now), arg)
                    costs.append(arg)
                elif action == "finish":
                    finished.append(arg)
                    if value < costs[arg] and arg + size > now:
                        refunds += 1
                    costs[arg] = value
                else:
                    delays.append(next(dt for dt in range(size + 1) if free(now + dt) >= arg))
            self.assertEqual(delays + [free(now)], expected)
            self.assertEqual(counts["refunds"], refunds)
            self.assertGreater(refunds, 0)
            self.assertNotEqual(finished, sorted(finished))
            self.assertEqual(sorted(finished), list(range(len(costs))))

    def test_methods_match_on_boundary_and_over_compactions(self):
        for size, rounds in ((1, 2), (129, 270)):
            report = run_lookup(seed=17, size=size, rounds=rounds, repeats=1)
            json.dumps(report, allow_nan=False)
            self.assertEqual(len(report["results"]), 8)
            for row in report["results"]:
                self.assertEqual(row["admissions"], size + rounds)
                self.assertEqual(row["completions"], size + rounds)
                self.assertEqual(row["seconds"], median(row["seconds_samples"]))
                best = min(record["seconds"] for record in report["results"]
                           if record["scenario"] == row["scenario"]
                           and record["policy"] != "controller")
                if row["seconds"]:
                    self.assertEqual(row["fastest_reference_ratio"], best / row["seconds"])
                if row["scenario"] == "heavy":
                    self.assertEqual(row["blocked"], row["queries"])


if __name__ == "__main__":
    unittest.main()
