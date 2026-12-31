"""Compare with literal parcel trips and a numbering-independent cycle oracle."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load(path):
    spec = importlib.util.spec_from_file_location("parcel_tracks", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(nxt, cost, queries, expected):
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries) == len(expected)
    for index, pair in enumerate(actual):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int
        assert pair == expected[index], (queries[index], pair, expected[index])


def orbit(nxt, cost, start):
    # Find the first repeated sensor without using the numbering convention.
    order, charges, visited = [], [0], {}
    sensor = start
    while sensor not in visited:
        visited[sensor] = len(order)
        order.append(sensor)
        charges.append(charges[-1] + cost[sensor])
        sensor = nxt[sensor]
    return order, charges, visited[sensor]


def reduce_cycle(trace, steps):
    order, charges, entry = trace
    if steps < entry:
        return order[steps], charges[steps]
    laps, remainder = divmod(steps - entry, len(order) - entry)
    index = entry + remainder
    return order[index], charges[index] + laps * (charges[-1] - charges[entry])


def small_trials(workload):
    rng = Random(49271)
    checked = 0
    for seed in (-7, 0, 1, 3, 6, 19, 277, 819):
        for n in (1, 2, 3, 7, 27, 73, 199, 324, 687, 1321):
            for m, h in ((0, 0), (1, 0), (8, 1), (19, 2), (1, 17), (5, 116),
                         (33, rng.randint(3, 420))):
                args = workload.generate(seed, n, m, h)
                assert len(args[2]) == m
                verify(*args, workload.direct(*args))
                checked += 1
    return checked


def boundary_trials(workload):
    nxt, cost, _ = workload.generate(819, 431, 0, 0)
    queries = []
    for s in range(len(nxt)):
        path, _, entry = orbit(nxt, cost, s)
        last = s
        while nxt[last] == last + 1:
            last += 1
        stops = (last + 1 - s, entry, len(path))
        for stop in stops:
            queries.extend(((s, max(0, stop-1)), (s, stop), (s, stop+1)))
    queries = tuple(queries)
    verify(nxt, cost, queries, workload.direct(nxt, cost, queries))
    return len(queries)


def long_trials(workload):
    checked = 0
    for n, m in ((1, 5), (128, 1), (2033, 9), (2033, 141), (6007, 322)):
        for seed in (0, 7, 286):
            nxt, cost, q = workload.generate(seed, n, m, 10**15)
            mixed = q + ((q[-1][0], 0), (q[0][0], 1), q[0], (q[0][0], 10**15-1))
            for requests in (q, mixed):
                expected = tuple(reduce_cycle(orbit(nxt, cost, s), k) for s, k in requests)
                verify(nxt, cost, requests, expected)
                checked += 1
    return checked


if __name__ == "__main__":
    workload = load(sys.argv[1])
    print(small_trials(workload), "small jobs,", boundary_trials(workload),
          "boundary queries and", long_trials(workload), "long jobs passed.")
