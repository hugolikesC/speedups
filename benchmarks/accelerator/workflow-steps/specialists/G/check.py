"""Compare against literal play and an independent per-request orbit."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("cinema_workload", path)
    if spec is None or spec.loader is None:
        raise ImportError("expected a Python workload file")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(nxt, cost, jobs, expected):
    answers = solve(nxt, cost, jobs)
    assert type(answers) is tuple and len(answers) == len(jobs) == len(expected)
    for job, got, want in zip(jobs, answers, expected):
        assert type(got) is tuple and len(got) == 2
        assert type(got[0]) is int and type(got[1]) is int
        assert got == want, (len(nxt), job, got, want)
    return answers


def orbit(nxt, start):
    # Follow links to the first repeat, without assuming contiguous IDs.
    seen, order = {}, []
    x = start
    while x not in seen:
        seen[x] = len(order)
        order.append(x)
        x = nxt[x]
    return order, seen[x]


def reference(cost, path, entry, steps):
    if steps < entry:
        return path[steps], sum(cost[x] for x in path[:steps])
    ring = path[entry:]
    full, part = divmod(steps-entry, len(ring))
    amount = sum(cost[x] for x in path[:entry])
    amount += full * sum(cost[x] for x in ring)
    amount += sum(cost[x] for x in ring[:part])
    return ring[part], amount


def small_cases(work):
    horizons = (0, 1, 2, 5, 8, 9, 10, 16, 17, 18, 21, 39, 87, 153)
    for trial in range(280):
        size = 1 + (trial * 191) % 509
        count = 1 + (trial * 13) % 25
        horizon = horizons[trial % len(horizons)]
        data = work.generate(trial * 137 - 130, size, count, horizon)
        verify(*data, work.direct(*data))
    assert solve(*work.generate(200, 83, 0, 10**15)) == ()

    # Test each address across both local and indexed thresholds, with
    # arbitrary mixes of long and short requests on the same input.
    for n in (1, 2, 7, 35, 127, 231):
        nxt, cost, _ = work.generate(101, n, 0, 0)
        jobs = tuple((s, t) for s in range(n) for t in (0, 1, 7, 8, 9, 10, 17, 18, 123))
        want = work.direct(nxt, cost, jobs)
        verify(nxt, cost, jobs, want)
        for i in range(0, len(jobs), 9):
            verify(nxt, cost, jobs[i+6:i+8], want[i+6:i+8])


def long_cases(work):
    huge = 10**15
    for n, count in ((1, 8), (9, 1), (61, 22), (1303, 4), (1729, 256), (4099, 11)):
        nxt, cost, jobs = work.generate(n*19, n, count, huge)
        expect = tuple(reference(cost, *orbit(nxt, s), t) for s, t in jobs)
        verify(nxt, cost, jobs, expect)

    nxt, cost, _ = work.generate(940, 3079, 0, 0)
    jobs, expect = [], []
    depths = set()
    for s in range(len(nxt)):
        path, entry = orbit(nxt, s)
        period = len(path) - entry
        assert entry <= 9 and period <= 120
        depths.add(entry)
        # Finish just before, exactly at and just after the entry card
        # following the largest whole number of laps that leaves room.
        boundary = entry + ((huge - entry - 1) // period) * period
        times = (max(0, entry-1), entry, entry+1, 8, 9,
                 boundary-1, boundary, boundary+1, huge, boundary)
        group = tuple((s, t) for t in times)
        answers = tuple(reference(cost, path, entry, t) for t in times)
        jobs.extend(group)
        expect.extend(answers)
        if s % 11 == 0:
            verify(nxt, cost, group, answers)
    assert depths == set(range(10))
    saved = verify(nxt, cost, tuple(jobs), tuple(expect))
    verify(nxt, cost, tuple(reversed(jobs)), tuple(reversed(expect)))
    assert saved == tuple(expect)
    return len(jobs)


if __name__ == "__main__":
    application = load_workload(sys.argv[1])
    small_cases(application)
    total = long_cases(application)
    print(f"OK, 280 direct trials plus boundary checks and {total} mixed orbit queries")
