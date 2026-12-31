"""Compare archive reports with the supplied reference and simple identities."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def _same(result, expected):
    assert type(result) is type(expected), (type(result), type(expected))
    if isinstance(expected, tuple):
        assert len(result) == len(expected)
        for got, want in zip(result, expected):
            _same(got, want)
    else:
        assert result == expected, (result, expected)


def _compare(app, jobs):
    expected = tuple(app.direct(*job) for job in jobs)
    result = solve(jobs)
    _same(result, expected)
    return result


def _check_totals(app):
    jobs = []
    expected = []
    for series in (1, 6):
        racks = tuple((i % series, 3 + i * 8, 7, 19) for i in range(18))
        pulls = ((series - 1, 12, 5, 3),) * 18
        data = {"racks": racks[::-1], "pulls": pulls}
        jobs.append(("sum", app.PULL_SOURCE, data))
        visits = 18 // series
        first = 3 + (series - 1) * 8
        last = 3 + 17 * 8
        expected.append(18 * 12 * visits * (first + last + 2 * (5 * 7 + 3 * 19)) // 2)

    # Adding one drawer contributes a new span from every possible start.
    running = 0
    for n in range(19):
        data = {"n": n, "setup": 12, "stride": 8, "scan": 3}
        jobs.append(("ranges", app.SPAN_SOURCE, data))
        running += sum(12 + k * 8 + (n - k) * 3 for k in range(n))
        expected.append(running)
    _same(_compare(app, tuple(jobs)), tuple(expected))


def _check_loans(app):
    for delay in (1, 2, 3):
        state = (250,) + (7, 12, 18)[:delay] + (0,)
        width = len(state) + 1
        shifts = tuple(tuple(int(i == j) for j in range(width))
                       for i in range(2, delay + 1))
        for pattern in ((0,), (18,), (0, 18), (3, 2, 0), (18, 18, 0, 1)):
            schedule = tuple(((1, 1) + (0,) * delay + (-amount,),
                              *shifts,
                              (0,) * (width - 1) + (amount,),
                              (0,) + (1,) * (delay + 1) + (0,))
                             for amount in pattern)
            hours = tuple(range(13)) + (117, 118, 119, 120)
            jobs = tuple(("step", "", (state, schedule, t)) for t in hours)
            results = _compare(app, jobs)
            # Simulate the physical queue with the old inventory at each hour.
            stock, due, usage = state[0], list(state[1:-1]), 0
            elapsed = 0
            for t, answer in zip(hours, results):
                while elapsed < t:
                    amount = pattern[elapsed % len(pattern)]
                    usage += sum(due)
                    stock += due.pop(0) - amount
                    due.append(amount)
                    elapsed += 1
                _same(answer, (stock, *due, usage))
                assert sum(answer[:-1]) == sum(state[:-1])


def _check_labels(app):
    nxt = (0,) + tuple(range(39))
    cost = (0,) + (26,) * 39
    queries = ((0, 200), (39, 0), (39, 1), (39, 38), (39, 39),
               (39, 40), (39, 200), (8, 7), (39, 1))
    job = ("walk", "", (nxt, cost, queries))
    expected = tuple((max(0, start - t), 26 * min(t, start)) for start, t in queries)
    _same(_compare(app, (job,)), (expected,))


def main(path):
    spec = spec_from_file_location("archive_workload", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    _compare(app, ())
    for seed in range(128):
        jobs = app.generate(seed, 1 + seed * 13 % 19)
        result = _compare(app, jobs)
        cut = len(jobs) // 2
        _same(solve(jobs[:cut]) + solve(jobs[cut:]), result)
    for seed in (173, 2053, 7919):
        _compare(app, app.generate(seed, 128))
    _check_totals(app)
    _check_loans(app)
    _check_labels(app)
    print("OK")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected the path to workload.py")
    main(sys.argv[1])
