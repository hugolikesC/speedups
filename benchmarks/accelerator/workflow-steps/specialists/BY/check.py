"""Validate exact endpoints and travel against two separate references."""

import importlib.util
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_model(path):
    spec = importlib.util.spec_from_file_location("carriage_model", path)
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)
    return model


def orbit(nxt, cost, state, remaining):
    # A general repeated-state check uses no assumption about numbering,
    # marker locations, cycle length or direction of the transitions.
    seen = {}
    total = 0
    while remaining and state not in seen:
        seen[state] = remaining, total
        total += cost[state]
        state = nxt[state]
        remaining -= 1
    if remaining:
        earlier, subtotal = seen[state]
        repeats, tail = divmod(remaining, earlier - remaining)
        total += repeats * (total - subtotal)
        for _ in range(tail):
            total += cost[state]
            state = nxt[state]
    return state, total


def verify(nxt, cost, queries, expected):
    result = solve(nxt, cost, queries)
    assert type(result) is tuple and len(result) == len(queries) == len(expected)
    for i, reply in enumerate(result):
        assert type(reply) is tuple and len(reply) == 2
        assert type(reply[0]) is int and type(reply[1]) is int
        assert reply == expected[i], (len(nxt), i, queries[i], reply, expected[i])


def check_small(model):
    lengths = (0, 1, 2, 4, 5, 7, 12, 31, 81, 127, 264)
    for trial in range(264):
        n = 1 + trial * 47 % 213
        m = trial * 3 % 19
        horizon = lengths[trial % len(lengths)]
        data = model.generate(731 * trial - 1397, n, m, horizon)
        verify(*data, model.direct(*data))

    # All possible starts and every cutoff near the short approach paths.
    for n in (*range(1, 41), 211, 673, 1193):
        nxt, cost, _ = model.generate(891 + n, n, 0, 0)
        queries = tuple((s, t) for t in range(10) for s in range(n))
        expected = model.direct(nxt, cost, queries)
        verify(nxt, cost, queries, expected)

    # Isolate small batches in a large table to exercise sparse discovery.
    for seed in range(16):
        data = model.generate(seed, 2101, 3, 55 + seed)
        verify(*data, model.direct(*data))


def check_large(model):
    h = 10**15
    for seed, n, m in ((1, 1, 4), (17, 3, 6), (8, 7, 8), (64, 17, 27),
                       (-59, 1251, 35), (2, 5627, 4), (5, 5627, 77)):
        nxt, cost, queries = model.generate(seed, n, m, h)
        expected = tuple(orbit(nxt, cost, s, k) for s, k in queries)
        verify(nxt, cost, queries, expected)
        verify(nxt, cost, queries[::-1], expected[::-1])

    nxt, cost, _ = model.generate(551, 5191, 0, h)
    # A single request must identify the program even from a restart.
    resets = [i for i, dest in enumerate(nxt) if dest <= i]
    probes = [(0, 5), (len(nxt) - 1, h), (0, h - 1)]
    for i in resets[:9]:
        probes.extend(((i, h), (i - 1, h - 2), (i - 2, 5)))
    probes.extend((probes[1], probes[3], (0, 0)))
    expected = tuple(orbit(nxt, cost, s, k) for s, k in probes)
    for request, answer in zip(probes, expected):
        verify(nxt, cost, (request,), (answer,))
    verify(nxt, cost, tuple(probes), expected)

    # Vary the last program from a parked datum to a sheet with both
    # approaches. Locate it alone and then through the batch directory.
    home = next(i + 1 for i in resets[2::3] if i >= 649)
    for size in range(1, 10):
        nxt, cost, _ = model.generate(551, home + size, 0, h)
        requests = tuple((s, h - s) for s in range(home, home + size))
        expected = tuple(orbit(nxt, cost, s, k) for s, k in requests)
        for request, answer in zip(requests, expected):
            verify(nxt, cost, (request,), (answer,))
        verify(nxt, cost, requests * 3, expected * 3)


if __name__ == "__main__":
    model = load_model(sys.argv[1])
    check_small(model)
    check_large(model)
    print("Passed 280 direct trials, 43 all-start sweeps and long walk checks")
