"""Compare against the application provided on the command line."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def compare(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            compare(x, y)
    else:
        assert type(expected) is int and actual == expected


def main(path):
    path = Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    import workload
    assert Path(workload.__file__).resolve() == path

    for seed in (0, 29, 4081):
        jobs = workload.generate(seed, 128)
        expected = tuple(workload.direct(*job) for job in jobs)
        # The generator appends one job at a time, so every prefix is a batch.
        for count in range(1, 129):
            batch = jobs[:count]
            assert batch == workload.generate(seed, count)
            result = solve(batch)
            assert type(result) is tuple and result == expected[:count]
        compare(result, expected)

        for kind, source, data in jobs:
            if kind == "walk":
                nxt, costs, queries = data
                entry = next(i for i in range(len(nxt)) if i not in nxt)
                for query in queries + ((entry, 0), (entry, 1), (nxt[entry], 200)):
                    job = kind, source, (nxt, costs, (query,))
                    compare(solve((job,)), (workload.direct(*job),))
            elif kind == "step":
                state, phases, _ = data
                period = len(phases) * (len(state) - 1)
                for ticks in (0, 1, period - 1, period, period + 1, 120):
                    job = kind, source, (state, phases, ticks)
                    compare(solve((job,)), (workload.direct(*job),))


if __name__ == "__main__":
    main(sys.argv[1])
