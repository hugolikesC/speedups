"""Differential driver for the two reviewed source modules."""

import importlib.util
import sys
from itertools import permutations, product

from improved import improved


def load(name, source):
    spec = importlib.util.spec_from_file_location(name, source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def tank_edges():
    yield "tank", (0, 0), ()
    yield "tank", (10**30, 7), ((0, 200), (8, 97), (7, 0))
    for flow, speed, depth in product(range(8), range(8), range(30)):
        yield "tank", (depth, speed), ((flow, 65 + depth), (7 - flow, 19))
    for flow in range(1, 7):
        for r in range(1, min(flow, 7 - flow) + 1):
            for slack in range(r):
                for n in range(30):
                    yield "tank", (20 + slack, flow - r), ((flow, n),)
                    yield "tank", (8 - slack, flow + r), ((flow, n),)


def print_edges():
    yield "print", (0, 0), ()
    yield "print", (-1234, 9999), ((3, 0), (4, 120), (3, 121), (15, 7))
    for gray, last, old in product(range(16), range(-7, 8), range(-7, 8)):
        yield "print", (last, old), ((gray, 36), (15 - gray, 5))


def dispatch_edges():
    yield "dispatch", (0, 0, 0, -1), ()
    states = ((0, 0, 0, -1), (0, 0, 0, 2), (15, 15, 15, 0),
              (901, -117, 86, 1), (-13, 29, -16, 2))
    for weights in product(range(1, 4), repeat=3):
        for state in states:
            yield "dispatch", state, ((weights, 107), (weights[::-1], 23))
    for weights in permutations((127, 128, 129)):
        a, b, c = weights
        d = a + b + c
        edges = (-d - 1, -d, 1 - d, -1, 0, 1, d - 1, d, d + 1)
        for u, v in product(edges, repeat=2):
            state = (0, a - b - u, a - c - v, 1)
            yield "dispatch", state, ((weights, 257), (weights[::-1], 99))
    for weights in permutations((1, 2, 97)):
        for state in states:
            for n in (0, 1, 31, 32, 99, 100, 199, 200, 301):
                yield "dispatch", state, ((weights, n),)
    yield "dispatch", (0, 0, 0, -1), (((1, 1, 1), 65535), ((1, 2, 5), 12))
    yield "dispatch", (0, 0, 0, 1), (((31001, 28003, 19001), 65535), ((3, 2, 1), 41))
    yield "dispatch", (1, 1, -2, 0), (((10**24, 4, 11), 512), ((5, 6, 1), 80))
    yield "dispatch", (-9, 4, 5, 1), (((17, 21, 26), 2048), ((111, 110, 109), 1849))


def main(original, challenge):
    trial = load("original", original)
    rival = load("challenge", challenge)
    methods = (trial.strong, trial.optimized, rival.competitor, improved)
    failures = 0
    total = 0

    def test(payload):
        nonlocal failures, total
        total += 1
        truth = trial.direct(payload)
        for method in methods:
            try:
                result = method(payload)
                if same(truth, result):
                    continue
                state, tally, events = result
                issue = (state, tally, len(events), events[:48])
            except Exception as exc:
                issue = repr(exc)
            failures += 1
            print("Mismatch", method.__name__, payload, "observed", issue,
                  "expected", (truth[0], truth[1], len(truth[2]), truth[2][:48]))
        return truth

    for seed in (1, 2):
        for name, data in trial.cases(seed).items():
            state, tally, events = test(data)
            print("seed", seed, name, "state", state, "tally", tally, "bytes", len(events))
    for group in (tank_edges, print_edges, dispatch_edges):
        before = total
        for payload in group():
            test(payload)
        print(group.__name__, total - before)

    test(("tank", (20, 3), ((4, 2600),)))
    test(("print", (0, 0), ((0, 2600),)))
    # A guarded rotation, a long constant winner, and an unhelpful credit path.
    for weights, n in (((10001, 10000, 9999), 12000),
                       ((100000, 1, 1), 10000), ((509, 503, 2), 800)):
        state, tally, events = test(("dispatch", (0, 0, 0, -1), ((weights, n),)))
        print("weights", weights, "state", state, "tally", tally, "bytes", len(events))
    print("Complete payloads", total, "comparisons", total * len(methods), "failures", failures)
    if failures:
        raise AssertionError("full reply or type mismatch")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the reviewed trial.py and competitor.py as the two arguments.")
    main(sys.argv[1], sys.argv[2])
