"""Check exact results and types against the archive workload."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def check(app):
    same(solve(()), ())
    schedules = {}
    for seed in (0, 7, -31, 99991):
        jobs = app.generate(seed, 128)
        expected = tuple(app.direct(*job) for job in jobs)
        saved = solve(jobs)
        same(saved, expected)
        # The generator supplies ordered prefixes. Reuse the reference
        # answers so each complete job needs just one direct simulation.
        for count in range(1, 128):
            result = solve(jobs[:count])
            assert type(result) is tuple and result == expected[:count]
        for kind, _, data in jobs:
            if kind == "step":
                state, schedule, _ = data
                schedules[len(state) - 2, len(schedule)] = (state, schedule)
        assert jobs == app.generate(seed, 128)
        same(saved, expected)

    # Exercise every delay and period, especially partially cleared queues.
    assert len(schedules) == 12
    edges = tuple(("step", "", (state, schedule, t))
                  for state, schedule in schedules.values()
                  for t in (0, 1, 2, 3, 4, 5, 117, 118, 119, 120))
    same(solve(edges), tuple(app.direct(*job) for job in edges))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the path to workload.py")
    spec = spec_from_file_location("archive", sys.argv[1])
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
