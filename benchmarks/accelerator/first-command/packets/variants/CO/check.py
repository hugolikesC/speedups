"""Compare complete batches and boundary cases to the supplied direct function."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def identical(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            identical(a, b)
    else:
        assert type(actual) is int and actual == expected


def check(workload):
    direct = workload.direct
    rentals = {}
    sample = None
    for seed in (0, 1, 2, 2**32 - 1):
        jobs = workload.generate(seed, 128)
        expected = tuple(direct(*job) for job in jobs)
        for count in range(1, 129):
            identical(solve(jobs[:count]), expected[:count])
        for count in (1, 3, 4, 17, 65, 127):
            assert workload.generate(seed, count) == jobs[:count]
        for kind, source, data in jobs:
            if kind == "step":
                state, schedule, _ = data
                rentals[len(schedule)] = (state, schedule)
            elif kind == "ranges":
                sample = source, data

    assert set(rentals) == {1, 2, 3, 4}
    for state, schedule in rentals.values():
        jobs = tuple(("step", "", (state, schedule, tick)) for tick in range(121))
        identical(solve(jobs), tuple(direct(*job) for job in jobs))

    source, data = sample
    jobs = tuple(("ranges", source, dict(data, n=n)) for n in range(19))
    identical(solve(jobs), tuple(direct(*job) for job in jobs))

    for width in range(2, 6):
        size = width * 2
        # One circuit, one feeder and both signs of lap cost.
        nxt = tuple(range(1, width)) + (size - 1, 0) + tuple(range(width, size - 1)) + (width,)
        for sign in (-1, 1):
            cost = tuple(sign * (i % 5 - 3) for i in range(size)) + (4,)
            jobs = []
            for origin in range(size + 1):
                for first in range(0, 201, 16):
                    queries = tuple((origin, t) for t in range(first, min(201, first + 16)))
                    jobs.append(("walk", "", (nxt, cost, queries)))
            for start in range(0, len(jobs), 128):
                batch = tuple(jobs[start:start + 128])
                identical(solve(batch), tuple(direct(*job) for job in batch))


if __name__ == "__main__":
    path, = sys.argv[1:]
    spec = spec_from_file_location("workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
