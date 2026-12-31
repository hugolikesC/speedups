"""Verify the specialist on the supplied book trolley workload."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def orbit(nxt, cost, x, remaining):
    # No label ordering or section layout is assumed here.
    seen = {}
    elapsed = 0
    while remaining and x not in seen:
        seen[x] = (remaining, elapsed)
        elapsed += cost[x]
        x = nxt[x]
        remaining -= 1
    if remaining:
        earlier, prior = seen[x]
        period = earlier - remaining
        laps, rest = divmod(remaining, period)
        elapsed += laps * (elapsed - prior)
        for _ in range(rest):
            elapsed += cost[x]
            x = nxt[x]
    return x, elapsed


def verify(data, expected):
    replies = solve(*data)
    assert type(replies) is tuple and len(replies) == len(expected)
    for i, pair in enumerate(replies):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == expected[i], (data[2][i], pair, expected[i])


def small(workload):
    sizes = (1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 15, 26, 33, 52, 79, 118,
             152, 213, 257, 419)
    for i in range(12):
        for j, size in enumerate(sizes):
            horizon = (0, 1, 3, 4, 5, 9, 25, 39, 83, 155)[(i + j) % 10]
            m = (7 * i + j) % 29
            data = workload.generate(37 * i - 11, size, m, horizon)
            verify(data, workload.direct(*data))

    # Visit every possible entry point, including the lift and partial branches.
    for n in (3, 4, 11, 19, 143, 1511):
        nxt, cost, _ = workload.generate(273, n, 0, 0)
        queries = tuple((i, k) for i in reversed(range(n)) for k in (0, 1, 2, 3, 4, 5, 11, 41))
        data = nxt, cost, queries
        verify(data, workload.direct(*data))


def large(workload):
    high = 10**15
    for i, (n, m) in enumerate(((1, 5), (2, 9), (4, 8), (47, 41), (1025, 73),
                                 (5203, 517), (8192, 21))):
        data = workload.generate(61 + i, n, m, high)
        nxt, cost, queries = data
        expected = tuple(orbit(nxt, cost, x, k) for x, k in queries)
        verify(data, expected)

    # The same isolated starts exercise both sparse and dense planning.
    nxt, cost, _ = workload.generate(790, 8192, 0, 0)
    mixed = ((8191, high), (8190, high - 1), (0, 25), (12, 24), (8191, high),
             (108, 0), (257, 73), (525, high), (1, 6), (0, 25), (8191, 26))
    expected = tuple(orbit(nxt, cost, x, k) for x, k in mixed)
    verify((nxt, cost, mixed), expected)
    verify((nxt, cost, mixed * 5), expected * 5)


if __name__ == "__main__":
    spec = spec_from_file_location("trolley_application", sys.argv[1])
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    small(workload)
    large(workload)
    print("Verified 240 small trials, all-stop sweeps and long sparse and dense walks")
