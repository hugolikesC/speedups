"""Check against a reviewed trial.py supplied as the first argument."""

import importlib.util
from itertools import product
import sys

from workloads import cases, label, special


def reference(payload):
    _, n, initial, batches = payload
    parents = list(initial)
    frames = []
    for batch in ((),) + batches:
        for node, target in batch:
            parents[node] = target
        row = []
        for start in range(n):
            cursor = start
            path = []
            for _ in range(3):
                cursor = parents[cursor]
                path.append(cursor)
            row.append(tuple(path))
        frames.append(tuple(row))
    return tuple(frames)


def check_job(payload, methods):
    tag, n, initial, batches = payload
    assert tag == "shuttle" and type(n) is int and n > 0
    assert type(initial) is tuple and len(initial) == n
    assert all(type(v) is int and 0 <= v < n for v in initial)
    assert type(batches) is tuple
    for batch in batches:
        assert type(batch) is tuple
        assert all(type(pair) is tuple and len(pair) == 2
                   and all(type(v) is int and 0 <= v < n for v in pair)
                   for pair in batch)
    expected = reference(payload)
    assert len(repr(payload)) < 1 << 20 and len(repr(expected)) < 1 << 20
    saved = []
    for method in methods:
        result = method(payload)
        assert type(result) is tuple and result == expected, method.__name__
        for frame in result:
            assert type(frame) is tuple and len(frame) == n
            assert all(type(path) is tuple and len(path) == 3
                       and all(type(x) is int for x in path) for path in frame)
        saved.append(result)
    return expected, saved


def edge_cases():
    yield ("shuttle", 1, (0,), ())
    yield ("shuttle", 1, (0,), ((), ((0, 0), (0, 0))))
    # Move nested branches, then reverse a move and write one child twice.
    yield ("shuttle", 8, (0, 0, 0, 1, 1, 3, 3, 4),
           (((3, 2), (5, 4)), (), ((3, 1), (6, 4), (6, 3))))
    # Exercise every three-node graph, including cycles and self-links.
    for links in product(range(3), repeat=3):
        all_changed = tuple((i, (p + 1) % 3) for i, p in enumerate(links))
        restore = ((1, (links[1] + 1) % 3), (1, links[1]))
        yield ("shuttle", 3, links, (restore, all_changed, ((0, 2),), ()))


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = (special, target.direct, target.strong, target.optimized)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)

    retained = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert tuple(jobs) == ("ordinary", "adverse") and jobs == cases(seed)
        for name, payload in jobs.items():
            assert type(payload) is tuple
            frames, saved = check_job(payload, methods)
            retained.append((frames, saved))
            changes = sum(x != y for a, b in zip(frames, frames[1:]) for x, y in zip(a, b))
            print(seed, name, "changed paths", changes, "of", (len(frames) - 1) * payload[1])
    for payload in edge_cases():
        retained.append(check_job(payload, methods))
    for expected, saved in retained:
        assert all(result == expected for result in saved)
    print("OK", len(retained), "jobs,", len(methods), "methods")


if __name__ == "__main__":
    main(sys.argv[1])
