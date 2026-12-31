"""Validate generated walks against literal previews and independent cycle sums."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(filename):
    spec = importlib.util.spec_from_file_location("guide_source", filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cycle_answer(nxt, cost, start, steps):
    # Locate the cycle with two pointers, without using the solver's index.
    slow = nxt[start]
    fast = nxt[nxt[start]]
    while slow != fast:
        slow = nxt[slow]
        fast = nxt[nxt[fast]]
    node = start
    drift = 0
    while node != slow and steps:
        drift += cost[node]
        node = nxt[node]
        slow = nxt[slow]
        steps -= 1
    if not steps:
        return node, drift

    entry = node
    period = 0
    gain = 0
    while True:
        gain += cost[node]
        period += 1
        node = nxt[node]
        if node == entry:
            break
    assert period <= 47
    laps, tail = divmod(steps, period)
    drift += laps * gain
    for _ in range(tail):
        drift += cost[node]
        node = nxt[node]
    return node, drift


def verify(inputs, answers):
    actual = solve(*inputs)
    assert type(actual) is tuple and len(actual) == len(inputs[2]) == len(answers)
    for request, pair, expected in zip(inputs[2], actual, answers):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int
        assert pair == expected, (request, pair, expected)
    return actual


def check(app):
    for seed in (-5, 0, 37, 692, 11245):
        for n, m in ((1, 5), (4, 8), (8, 19), (15, 11), (36, 27),
                     (94, 31), (128, 16), (157, 0), (320, 1)):
            for horizon in (0, 1, 8, 9, 17, 53, 133, 263):
                inputs = app.generate(seed, n, m, horizon)
                verify(inputs, app.direct(*inputs))

    # Three short trails feed a fourth, which joins partway round the
    # highlights. The ninth step from clip 63 still precedes that join.
    nxt, cost, _ = app.generate(8, 131, 0, 0)
    probes = ((43, 18), (51, 12), (54, 11), (60, 16),
              (63, 9), (63, 10), (63, 11), (63, 12))
    inputs = nxt, cost, probes
    verify(inputs, app.direct(*inputs))

    # Discover trails in both orders and stop on either side of each join.
    for seed in (8, 237, 501):
        nxt, cost, _ = app.generate(seed, 131, 0, 0)
        starts = tuple(range(len(nxt)))
        for order in (starts, starts[::-1]):
            queries = tuple((x, k) for k in (35, 9, 10, 13, 16, 20, 27, 36, 47, 63)
                            for x in order)
            inputs = nxt, cost, queries
            verify(inputs, app.direct(*inputs))

    h = 10**15
    for n, m in ((1, 3), (7, 22), (130, 203), (1378, 1), (1523, 9), (2150, 317)):
        for seed in (0, 400, 999):
            inputs = app.generate(seed, n, m, h)
            nxt, cost, queries = inputs
            expected = tuple(cycle_answer(nxt, cost, x, k) for x, k in queries)
            saved = verify(inputs, expected)
            # Mix the very long walks with shorter previews from the same
            # catalogue, including repeats and the index cutoff.
            mixed = queries + tuple((x, k) for x, _ in queries[:8]
                                    for k in (0, 1, 8, 9, 130, 131, h, h - 1))
            mixed = ((queries[0][0], 0),) + mixed[::-1] + mixed[:1]
            verify((nxt, cost, mixed), tuple(cycle_answer(nxt, cost, x, k) for x, k in mixed))
            assert saved == expected
            assert inputs == app.generate(seed, n, m, h)


if __name__ == "__main__":
    check(load_application(sys.argv[1]))
