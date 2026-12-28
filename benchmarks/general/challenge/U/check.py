"""Replay with python3 -B check.py PATH_TO_TRIAL_PY."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from competitor import competitor


def check(target, payload):
    before = repr(payload)
    expected = target.direct(payload)
    assert type(expected) is tuple and len(expected) == len(payload[2])
    for solve in (competitor, target.strong, target.optimized):
        answer = solve(payload)
        assert type(answer) is tuple and len(answer) == len(expected)
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in answer)
        assert answer == expected, (solve.__name__, payload)
        assert repr(payload) == before
    return expected


def examples():
    top = (1 << 256) - 1
    for n in range(6):
        for data in product((1, 2, 4), repeat=n):
            axis = tuple(range(sum(data) + 2))
            limits = axis + axis[::-1] + (top,)
            yield "wrap", data, limits
            yield "jobs", data, limits

    edges = [(u, v) for u in range(3) for v in range(3) if u != v]
    for delays in product((None, 0, 2), repeat=len(edges)):
        graph = [[] for _ in range(3)]
        for (u, v), delay in zip(edges, delays):
            if delay is not None:
                graph[u].append((v, delay))
        yield "hops", tuple(map(tuple, graph)), (2, 0, 1, 0, top)

    for kind in ("wrap", "jobs"):
        yield kind, (), ()
        yield kind, (top, 1, 2, top - 1), (top, 0, top - 1, 1, 2, 3, top)
    yield "hops", ((),), ()
    yield "hops", (((0, 0), (1, top), (1, 3), (2, 0)),
                   ((3, 0),), ((1, 0), (3, 9)), ()), (0, 2, 3, 9, top, 0)
    yield "hops", (((1, top),), ()), (top - 1, top, 0)
    yield "wrap", (3,) * 160, tuple(range(0, 481)) + (3, 7, 480, 0)
    yield "jobs", tuple(1 << j for j in range(17, -1, -1)), (0, 1, 7, 10, 4, 9, top)
    for seed in (1, 2):
        rng = Random(seed)
        for n in (5, 22, 64, 65):
            graph = tuple(tuple((rng.randrange(n), rng.randrange(23)) for _ in range(5))
                          for _ in range(n))
            yield "hops", graph, tuple(rng.randrange(25) for _ in range(40))
        for kind in ("wrap", "jobs"):
            items = tuple(rng.randrange(1, 100) for _ in range(80))
            yield kind, items, tuple(rng.randrange(sum(items) + 1) for _ in range(200))


def main(path):
    spec = spec_from_file_location("review_target", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        for name, payload in target.cases(seed).items():
            expected = check(target, payload)
            saved.append((competitor(payload), expected))
            for end in (0, 1, 12, 65):
                assert competitor((*payload[:2], payload[2][:end])) == expected[:end]
            print(name, seed, len(expected), "answers", len(set(expected)), "distinct")
    total = 0
    for payload in examples():
        check(target, payload)
        total += 1
    assert all(answer == original for answer, original in saved)
    print("passed all eight jobs and", total, "additional inputs")


if __name__ == "__main__":
    main(sys.argv[1])
