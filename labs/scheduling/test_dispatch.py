"""Independent, deterministic tests and small offline scheduling comparisons."""

from itertools import permutations, product
from random import Random
from statistics import median
from time import process_time_ns
import unittest

if __package__:
    from . import dispatch as engine
    from .dispatch import Job, Limits, Run, lower_bound_ms, metrics, simulate, validate
else:
    import dispatch as engine
    from dispatch import Job, Limits, Run, lower_bound_ms, metrics, simulate, validate


def _fits(j, start, scheduled, limits):
    # Direct summation over the prefix, without expiry lists or searches.
    recent = [r.job for r in scheduled if 0 <= start - r.start_ms < limits.window_ms]
    active = sum(r.job.seats for r in scheduled if r.start_ms <= start < r.end_ms)
    return (start >= j.arrival_ms
            and j.seats + active <= limits.inflight
            and j.seats + sum(k.seats for k in recent) <= limits.seats
            and j.work + sum(k.work for k in recent) <= limits.work)


def _tick(jobs, limits, policy):
    # Tick by tick reference independent of the event engine and priority tree.
    pending = sorted(jobs, key=lambda j: j.arrival_ms)
    out = []
    t = 0
    while pending:
        ready = [j for j in pending if j.arrival_ms <= t]
        if policy == "fifo":
            ready = ready[:1]
        eligible = [j for j in ready if _fits(j, t, out, limits)]
        if not eligible:
            t += 1
            continue
        if policy == "heavy":
            j = max(eligible, key=lambda k: k.work * limits.seats + k.seats * limits.work)
        elif policy == "long":
            j = max(eligible, key=lambda k: k.duration_ms)
        elif policy == "short":
            j = min(eligible, key=lambda k: k.duration_ms)
        else:
            j = eligible[0]
        pending.remove(j)
        out.append(Run(j, t, t + j.duration_ms))
    return out


def _exact_end(jobs, limits):
    """Small oracle over all start orders, including policies that wait.

    In a fixed order the earliest feasible starts minimize completion time.
    By induction each earlier job starts and expires no later than in any
    feasible comparison schedule of that order. At a comparison start, the
    greedy prefix has no extra active seats or unexpired charges, so this
    next job also starts no later. Permuting covers every possible order.
    """
    def finish(order):
        scheduled, t = [], 0
        for j in order:
            t = max(t, j.arrival_ms)
            while not _fits(j, t, scheduled, limits):
                t += 1
            scheduled.append(Run(j, t, t + j.duration_ms))
        return max((r.end_ms for r in scheduled), default=0)
    return min(finish(order) for order in permutations(jobs))


def workloads():
    # Deliberate ordering puts jobs that cannot run together first.
    paired = [Job(i, 0, 5, 6, 2) for i in range(96)]
    paired += [Job(i + 96, 0, 5, 4, 1) for i in range(96)]
    yield "paired", paired, Limits(10, 4, 10, 3)

    # Integer formulas give bursts with varying seat, time and work demands.
    burst = [Job(i, 23 * (i // 11), 3 + 7*i % 18,
                 3 + (11*i*i + 4*i) % 33, 1 + (i//3 + i*i) % 3)
             for i in range(231)]
    yield "bursts", burst, Limits(31, 11, 75, 5)

    # Spending six units at t=9 blocks an eight-unit job until t=19.
    # A scheduler that waits at t=9 can start the long job at t=10.
    adverse = [Job("A", 0, 1, 4), Job("B", 1, 100, 8), Job("C", 9, 1, 6)]
    yield "wait_wins", adverse, Limits(10, 10, 10, 2)


def benchmark():
    result = {}
    for name, jobs, limits in workloads():
        result[name] = {}
        for policy in ("fifo", "fit"):
            schedule = simulate(jobs, limits, policy)
            validate(jobs, limits, schedule)
            result[name][policy] = metrics(schedule)
    return result


def _varied_seats(n):
    seats = list(range(1, n+1))
    Random(231).shuffle(seats)
    jobs = [Job(i, 19*i % 11, 2 + i % 13, 1 + 7*i % 31, seats[i])
            for i in range(n)]
    return sorted(jobs, key=lambda j: j.arrival_ms), Limits(10, 4*n, 110, 2*n)


def index_benchmark(n=1024):
    """Optional CPU comparison. Time just one first-feasible pass per sample."""
    jobs, limits = _varied_seats(n)
    rank = engine._policies(limits)["first"]
    indexes = (engine._Rows, engine._Blocks)
    samples = {index: [] for index in indexes}
    expected = simulate(jobs, limits, "first")
    validate(jobs, limits, expected)
    for repeat in range(4):
        for index in indexes[::(-1 if repeat % 2 else 1)]:
            start = process_time_ns()
            runs = engine._schedule(jobs, limits, rank, index)
            elapsed = process_time_ns() - start
            if runs != expected:
                raise AssertionError("index mismatch")
            if repeat:
                samples[index].append(elapsed)
    rows, blocks = (median(samples[index]) for index in indexes)
    return dict(jobs=len(jobs), makespan_ms=metrics(expected)["makespan_ms"],
                rows_cpu_ns=rows, blocks_cpu_ns=blocks, speedup=rows/blocks)


class DispatchTests(unittest.TestCase):
    def test_boundary_and_ties(self):
        # The scan includes the right endpoint and excludes the left.
        jobs = [Job("B", 0, 3, 4, 2), Job("A", 0, 10, 2), Job(0, 9, 3, 6, 3)]
        limits = Limits(10, 3, 6, 3)
        schedule = simulate(iter(jobs), limits, "first")
        self.assertEqual([r.start_ms for r in schedule], [0, 0, 10])
        self.assertEqual([r.job for r in schedule], jobs)
        validate(jobs, limits, reversed(schedule))
        # Expiry of rolling charges alone cannot release occupied seats.
        long = [Job(1, 0, 20, 2, 2), Job(2, 3, 1, 2, 2)]
        self.assertEqual(simulate(long, limits, "fit")[-1].start_ms, 20)
        # Free seats alone cannot release unexpired charges.
        gap = [Job(1, 4, 1, 5), Job(2, 5, 1, 4)]
        self.assertEqual(simulate(gap, limits)[-1].start_ms, 14)
        self.assertEqual(simulate([], limits), [])
        self.assertTrue(all(v == 0 for v in metrics([]).values()))

    def test_sparse_and_zero_work(self):
        horizon = 10**15
        jobs = [Job(i, horizon + (i % 2) * horizon, 10, 0) for i in range(6)]
        limits = Limits(7, 3, 0, 2)
        runs = simulate(jobs, limits)
        validate(jobs, limits, runs)
        self.assertEqual([r.job.id for r in runs], [0, 2, 4, 1, 3, 5])
        self.assertEqual(metrics(runs)["makespan_ms"], horizon + 20)

    def test_extreme_report_rates(self):
        # A valid integer schedule can have a rate above the float range.
        import json
        if __package__:
            from . import plan
        else:
            import plan

        huge = 10**307
        for duration in (1, 7):
            limits = dict(window_ms=1, seats=1, work=huge, inflight=1)
            row = dict(id="x", arrival_ms=0, duration_ms=duration, work=huge)
            report = plan.schedule(dict(limits=limits, jobs=[row]))
            self.assertTrue(report["optimal_makespan_proved"])
            self.assertEqual(report["lower_bound_ms"], duration)
            rate = report["metrics"]["work_per_s"]
            self.assertIs(type(rate), int)
            self.assertLessEqual(2 * abs(rate * duration - 1000 * huge), duration)
            self.assertEqual(json.loads(json.dumps(report, allow_nan=False)), report)

        seats = 10**310
        jobs = [Job(1, 0, 1, 0, seats), Job(2, 0, 1, 0, seats)]
        runs = simulate(jobs, Limits(1, seats, 0, seats), "fifo")
        report = metrics(runs)
        self.assertEqual(report["seats_per_s"], 1000 * seats)
        self.assertEqual(report["mean_inflight"], seats)
        self.assertIs(type(report["mean_seat_wait_ms"]), float)
        self.assertEqual(report["mean_seat_wait_ms"], 0.5)
        runs = simulate(jobs, Limits(2 * seats, seats, 0, seats), "fifo")
        self.assertEqual(metrics(runs)["mean_seat_wait_ms"], seats)

    def test_metrics(self):
        jobs = [Job("x", 5, 20, 2, 2), Job("y", 5, 5, 3)]
        limits = Limits(10, 6, 10, 2)
        runs = simulate(jobs, limits, "fifo")
        m = metrics(iter(runs))
        self.assertEqual((m["jobs"], m["seats"], m["work"]), (2, 3, 5))
        self.assertEqual((m["makespan_ms"], m["work_per_s"]), (25, 200.0))
        self.assertEqual((m["p50_wait_ms"], m["p95_wait_ms"]), (0, 20))
        self.assertEqual((m["p99_latency_ms"], m["max_latency_ms"]), (25, 25))
        self.assertAlmostEqual(m["mean_inflight"], 45/25)
        self.assertAlmostEqual(m["mean_seat_wait_ms"], 20/3)

    def test_policy_against_ticks(self):
        rng = Random(13579)
        for _ in range(80):
            limits = Limits(rng.randrange(1, 9), rng.randrange(1, 8),
                            rng.randrange(12), rng.randrange(1, 8))
            jobs = [Job(i, rng.randrange(16), rng.randrange(1, 10),
                        rng.randrange(limits.work + 1),
                        rng.randrange(1, min(limits.inflight, limits.seats)+1))
                    for i in range(rng.randrange(1, 12))]
            alternatives = []
            for policy in ("fifo", "first", "heavy", "long", "short"):
                actual = simulate(jobs, limits, policy)
                validate(jobs, limits, actual)
                self.assertEqual(actual, _tick(jobs, limits, policy))
                if policy != "fifo":
                    alternatives.append(actual)
            fit = simulate(jobs, limits)
            # With at most eleven jobs the nearest-rank p95 is the maximum.
            def score(runs):
                return (max(r.end_ms for r in runs),
                        max(r.start_ms-r.job.arrival_ms for r in runs),
                        sum(r.job.seats*(r.start_ms-r.job.arrival_ms) for r in runs))
            self.assertEqual(fit, min(alternatives, key=score))
            self.assertEqual(simulate(iter(jobs), limits), fit)

    def test_varied_seats(self):
        for n in (32, 37):
            jobs, lim = _varied_seats(n)
            # Add equal seat counts and zero work without changing cardinality.
            jobs.extend(Job(n+i, 10, 2, 0, i+1) for i in range(8))
            self.assertIs(engine._index_type(jobs), engine._Rows if n == 32 else engine._Blocks)
            for policy, rank in engine._policies(lim).items():
                reference = _tick(jobs, lim, policy)
                for index in (engine._Rows, engine._Blocks):
                    actual = engine._schedule(jobs, lim, rank, index)
                    validate(jobs, lim, actual)
                    self.assertEqual(actual, reference)
                self.assertEqual(simulate(jobs, lim, policy), reference)

    def test_exhaustive_validator(self):
        # 256 complete assignments for each cap. Check all simultaneous
        # groups and each integer time until the last job finishes.
        jobs = [Job(0, 0, 1, 1, 2), Job(1, 0, 1, 2),
                Job(2, 0, 1, 4), Job(3, 0, 2, 1)]
        for limits in (Limits(2, 3, 100, 6), Limits(2, 20, 5, 6),
                       Limits(2, 20, 100, 2)):
            outcomes = set()
            for starts in product(range(4), repeat=4):
                runs = [Run(j, t, t + j.duration_ms) for j, t in zip(jobs, starts)]
                ok = True
                for t in range(6):
                    active = [r for r in runs if r.start_ms <= t < r.end_ms]
                    recent = [r for r in runs if t-1 <= r.start_ms <= t]
                    ok &= sum(r.job.seats for r in active) <= limits.inflight
                    ok &= sum(r.job.work for r in recent) <= limits.work
                    ok &= sum(r.job.seats for r in recent) <= limits.seats
                outcomes.add(ok)
                if ok:
                    validate(jobs, limits, runs)
                else:
                    with self.assertRaises(ValueError):
                        validate(jobs, limits, runs)
            self.assertEqual(outcomes, {False, True})

    def test_bound_against_exact_search(self):
        self.assertEqual(lower_bound_ms([], Limits(1, 1, 0, 1)), 0)
        rng = Random(222)
        for _ in range(32):
            lim = Limits(rng.randrange(1, 7), rng.randrange(1, 6),
                         rng.randrange(8), rng.randrange(1, 6))
            jobs = [Job(i, rng.randrange(1, 9), rng.randrange(1, 9),
                        rng.randrange(lim.work + 1),
                        rng.randrange(1, min(lim.seats, lim.inflight) + 1))
                    for i in range(4)]
            bound = lower_bound_ms(iter(jobs), lim)
            exact = _exact_end(jobs, lim) - min(j.arrival_ms for j in jobs)
            self.assertLessEqual(bound, exact)
            for policy in ("fit", "fifo"):
                self.assertLessEqual(exact, metrics(simulate(jobs, lim, policy))["makespan_ms"])
        # Zero work. Three jobs each require a strict majority of active
        # seats, so the jobs cannot overlap even though the area bound is 9.
        jobs = [Job(i, 7, 5, 0, 3) for i in range(3)]
        self.assertEqual(lower_bound_ms(jobs, Limits(1, 20, 0, 5)), 15)

    def test_bad_data(self):
        limits = Limits(2, 3, 8, 2)
        for start, duration, work, seats in [(-1, 1, 1, 1), (0, 0, 1, 1),
                                              (0, 1, -1, 1), (0, 1, 1, 0),
                                              (0, 1, 1.5, 1), (0, 1, 1, True)]:
            with self.assertRaises(ValueError):
                Job(1, start, duration, work, seats)
        with self.assertRaises(ValueError):
            Limits(0, 1, 1, 1)
        j = Job("x", 1, 2, 3)
        for jobs in ([j, j], [Job(1, 0, 1, 9)], [Job(2, 0, 1, 0, 3)]):
            with self.assertRaises(ValueError):
                simulate(jobs, limits)
        with self.assertRaises(ValueError):
            simulate([j], limits, "unknown")
        for runs in ([], [Run(j, 0, 2)], [Run(j, 1, 2)], [Run(j, 1, 3)]*2,
                     [Run(j, 1.0, 3)], [Run(Job("x", 1, 2, 1), 1, 3)]):
            with self.assertRaises(ValueError):
                validate([j], limits, runs)

    def test_wins_and_loss(self):
        (name, paired, cap), (_, burst, cap2), (_, adverse, cap3) = workloads()
        self.assertEqual(name, "paired")
        fifo = metrics(simulate(paired, cap, "fifo"))
        fit = metrics(simulate(paired, cap))
        self.assertEqual((fifo["makespan_ms"], fit["makespan_ms"]), (1435, 955))
        # Total work fills 96 windows. The last start cannot precede 950,
        # and every duration is 5, so this layout is optimal.
        self.assertEqual(lower_bound_ms(paired, cap), 955)
        self.assertEqual(_exact_end([paired[i] for i in (0, 1, 96, 97)], cap), 15)
        self.assertLess(metrics(simulate(burst, cap2))["makespan_ms"],
                        metrics(simulate(burst, cap2, "fifo"))["makespan_ms"])
        # An offline optimum waits at t=0, starts B at t=1 and allows
        # A and C together at t=11. No schedule can finish B before 101.
        self.assertEqual(_exact_end(adverse, cap3), 101)
        self.assertEqual(metrics(simulate(adverse, cap3, "fifo"))["makespan_ms"], 110)
        self.assertEqual(metrics(simulate(adverse, cap3))["makespan_ms"], 119)


def run():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(DispatchTests)
    if not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful():
        raise AssertionError("dispatch tests failed")
    return benchmark()


if __name__ == "__main__":
    data = run()
    print("case policy span_ms work_per_s p95_wait_ms p99_latency_ms")
    for name, policies in data.items():
        for policy, row in policies.items():
            print(name, policy, row["makespan_ms"], round(row["work_per_s"], 3),
                  row["p95_wait_ms"], row["p99_latency_ms"])
