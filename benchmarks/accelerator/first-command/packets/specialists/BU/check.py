"""Compare each complete answer with a fresh evaluation of the original jobs."""

from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for value, reference in zip(actual, expected):
            exact(value, reference)
    else:
        assert type(expected) is int and actual == expected, (actual, expected)


def compare(app, jobs):
    saved = deepcopy(jobs)
    answer = solve(jobs)
    assert saved == jobs
    reference = tuple(app.direct(*job) for job in jobs)
    exact(answer, reference)
    split = len(jobs) // 2
    exact(solve(jobs[:split]) + solve(jobs[split:]), reference)
    exact(solve(jobs[::-1]), reference[::-1])
    return answer


def hand_cases(app):
    budget = {"rates": ((1, 500, 50, 40), (2, 800, 45, 38)),
              "duties": ((1, 48, 3, 10), (2, 4, 5, 20), (1, 2, 8, 32))}
    route = ((1, 0, 3, 1), (-15, -20, 7, -4),
             ((2, 0), (2, 1), (2, 2), (2, 5), (1, 200)))
    rotation = ((3, -1, 0), (((0, 1, 0, 0), (1, 0, 0, -7), (1, 0, 1, 0)),), 3)
    jobs = (("sum", app.SUM_SOURCE, budget),
            ("ranges", app.RANGES_SOURCE, {"n": 2, "leg": 150, "dwell": 20}),
            ("walk", "", route), ("step", "", rotation),
            ("ranges", app.RANGES_SOURCE, {"n": 18, "leg": 300, "dwell": 45}))
    answer = compare(app, jobs)
    # The queue releases 3, -1 and -4 in that order.
    exact(answer, (61900, 150, ((2, 0), (3, 7), (1, 3), (0, -52), (1, -3500)),
                   (-8, -11, -2), 327420))


def rotation_cases(app):
    for fleet in range(1, 5):
        state = (-90, 180, 15, -3)[:fleet] + (0,)
        tally = tuple(int(i in (0, fleet)) for i in range(fleet + 1)) + (0,)
        for phases in range(1, 5):
            offsets = (-17, 7, -50, 8)[:phases]
            schedule = []
            for offset in offsets:
                rows = []
                for bus in range(fleet):
                    incoming = (bus + 1) % fleet
                    row = tuple(int(i == incoming) for i in range(fleet + 1))
                    rows.append(row + (offset if incoming == 0 else 0,))
                schedule.append(tuple(rows) + (tally,))
            span = fleet * phases
            counts = (0, 1, 2, 11, 12, 13, 3 * span - 1, 3 * span, 3 * span + 1)
            counts += tuple(range(109, 121))
            jobs = tuple(("step", "", (state, tuple(schedule), t)) for t in counts)
            for t, result in zip(counts, compare(app, jobs)):
                # Rotation preserves the sum except for the incoming adjustments.
                expected = sum(state) + sum(offsets[i % phases] for i in range(t))
                assert sum(result[:-1]) == expected


def route_cases(app):
    for loop in (2, 14, 34):
        for tail in (0, 1, 6):
            size = loop + tail
            cost = tuple(-27 if i in (0, loop // 2) else i % 19 - 9
                         for i in range(size))
            for terminal in (0, loop // 2):
                nxt = tuple(range(1, loop)) + (0,)
                if tail:
                    nxt += tuple(range(loop + 1, size)) + (terminal,)
                starts = (0, loop - 1, size - 1, loop if tail else 0)
                queries = tuple((start, t) for start in starts
                                for t in (tail, tail + loop, 200 - loop, 200))
                answers, = compare(app, (("walk", "", (nxt, cost, queries)),))
                # After reaching the loop, an extra lap changes only the cost.
                for a, b in zip(answers[::2], answers[1::2]):
                    assert a[0] == b[0] and b[1] - a[1] == sum(cost[:loop])


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Supply the application workload.py as the only argument")
    source = Path(sys.argv[1]).resolve(strict=True)
    assert source.name == "workload.py"
    sys.path.insert(0, str(source.parent))
    import workload as app
    assert Path(app.__file__).resolve() == source
    hand_cases(app)
    rotation_cases(app)
    route_cases(app)
    compare(app, app.generate(0, 0))
    for i in range(144):
        seed = (i - 72) * 31013
        count = i % 12 + 1
        jobs = app.generate(seed, count)
        assert jobs == app.generate(seed, count)
        compare(app, jobs)
    for seed in (0, -1, 1, 319, -(1 << 80) + 145):
        compare(app, app.generate(seed, 128))
    print("Passed 144 short batches, five full batches, empty input and edge cases.")


if __name__ == "__main__":
    main()
