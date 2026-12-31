"""Compare complete reports with the application supplied on the command line."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fast import solve


def verify(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for item, reference in zip(actual, expected):
            verify(item, reference)
    else:
        assert type(actual) is int and actual == expected


def main(path):
    spec = spec_from_file_location("depot", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    fleets = {}
    routes = {}
    for seed in (0, -17, 53, 2**61 + 9):
        jobs = app.generate(seed, 128)
        expected = tuple(app.direct(*job) for job in jobs)
        for count in range(1, 129):
            verify(solve(jobs[:count]), expected[:count])
        assert jobs == app.generate(seed, 128)
        for kind, _, data in jobs:
            if kind == "step":
                state, schedule, _ = data
                fleets[len(state), len(schedule)] = state, schedule
            elif kind == "walk":
                nxt, cost, _ = data
                routes[len(nxt) == nxt.index(0) + 1] = nxt, cost

    # Exercise every number of retained initial batches and schedule wraps.
    assert {d for d, period in fleets} == {2, 3, 4, 5}
    tests = []
    for state, schedule in fleets.values():
        for ticks in (*range(9), 120):
            tests.append(("step", "", (state, schedule, ticks)))

    # Check short and long request paths on identical starting positions.
    assert len(routes) == 2
    for nxt, cost in routes.values():
        size = nxt.index(0) + 1
        for start in (0, size - 1, len(nxt) - 1):
            for steps in (0, 1, size - 1, size, size + 1, 200):
                for repeats in (1, 2, 3):
                    queries = ((start, steps),) * repeats
                    tests.append(("walk", "", (nxt, cost, queries)))
    for pos in range(0, len(tests), 128):
        batch = tuple(tests[pos:pos + 128])
        verify(solve(batch), tuple(app.direct(*job) for job in batch))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply the application file")
    main(sys.argv[1])
