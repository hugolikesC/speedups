"""Check complete packets with the designated application as the oracle."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for got, want in zip(actual, expected):
            exact(got, want)
    else:
        assert actual == expected, (actual, expected)


def main(path):
    workload = load("workload", path)
    solve = load("fast", Path(__file__).with_name("fast.py")).solve
    for seed in (1, 17, 303):
        jobs = workload.generate(seed, 128)
        expected = tuple(workload.direct(*job) for job in jobs)
        for count in range(1, 129):
            exact(solve(jobs[:count]), expected[:count])

    # Cover all phases and partly filled buffers with zero feed in the mix.
    for stages in (1, 2, 3):
        state = (8000,) + (3, 5, 7)[:stages] + (23,)
        for period in range(1, 5):
            schedule = tuple(workload._advance(stages, f) for f in (21, 0, 18, 24)[:period])
            jobs = tuple(("step", "", (state, schedule, t)) for t in (*range(10), 119, 120))
            exact(solve(jobs), tuple(workload.direct(*job) for job in jobs))

    # Two leaders and a maximum-length loop next to a two-position loop.
    nxt = (1, 2, 3, 4, 5, 6, 7, 8, 9, 2, 11, 10)
    cost = (40, 95, 200, 210, 280, 300, 200, 280, 300, 210, 210, 200)
    jobs = tuple(("walk", "", (nxt, cost, tuple((s, t) for s in range(len(nxt)))))
                 for t in (*range(20), 199, 200))
    exact(solve(jobs), tuple(workload.direct(*job) for job in jobs))


if __name__ == "__main__":
    main(sys.argv[1])
