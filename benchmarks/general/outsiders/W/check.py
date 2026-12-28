"""Pass the reviewed trial.py as the first command line argument."""

import importlib.util
import sys

from workloads import cases, label, special


def oracle(payload):
    kind, initial, jobs, edits = payload
    assert kind == "trip"
    table = dict(initial)
    frames = []
    for frame in range(len(edits) + 1):
        if frame:
            key, new = edits[frame - 1]
            if new is None:
                table.pop(key, None)
            else:
                table[key] = new
        results = []
        for start, budget in jobs:
            durations = []
            while budget and start in table:
                start, minutes = table[start]
                durations.append(minutes)
                budget -= 1
            results.append((start, sum(durations)))
        frames.append(tuple(results))
    return tuple(frames)


def check(payload, methods):
    expected = oracle(payload)
    before = repr(payload)
    assert len(before) < 2**20 and len(repr(expected)) < 2**20
    replies = []
    for method in methods:
        result = method(payload)
        assert type(result) is tuple and len(result) == len(expected)
        for panel in result:
            assert type(panel) is tuple and len(panel) == len(payload[2])
            for pair in panel:
                assert type(pair) is tuple and len(pair) == 2
                assert all(type(value) is int for value in pair)
        assert result == expected, (method.__name__, payload)
        assert repr(payload) == before
        replies.append(result)
    return expected, replies


def edges():
    # A repeated visit to one station multiplies the effect of a time edit.
    yield ("trip", ((6, (7, 2)), (7, (6, 3))),
           ((6, 5), (6, 1), (6, 5), (7, 0), (9, 3)),
           ((6, (7, 4)), (7, None), (7, (8, 5)), (8, (9, 1)),
            (9, (8, 2)), (6, (7, 4)), (8, None), (8, None)))
    # A missing starting address is later linked, rerouted and removed.
    yield ("trip", (), ((3, 4), (3, 1), (4, 3)),
           ((3, None), (3, (3, 2)), (3, (3, 1)), (3, (4, 7)),
            (5, (5, 2)), (4, (5, 3)), (3, None), (5, None)))
    yield ("trip", (), (), ((4, (9, 1)), (4, None)))
    yield ("trip", ((1, (2, 3)),), ((1, 2), (2, 2)), ())
    # Many jobs share the first station, but a separate path stays quiet.
    initial = ((1, (2, 3)), (2, (4, 6)), (3, (4, 5)), (9, (10, 7)))
    jobs = tuple((1, 1 + i % 3) for i in range(70)) + ((9, 3),)
    changes = tuple((1, (2 + i % 2, i + 1)) for i in range(12))
    yield "trip", initial, jobs, changes + ((9, (10, 9)),)
    # All positions change together, followed by an insertion and a no-op.
    yield ("trip", ((0, (1, 1)),), ((0, 4),) * 3,
           ((0, (1, 2)), (0, (2, 3)), (2, (9, 1)), (2, (9, 1))))


def main():
    spec = importlib.util.spec_from_file_location("range_target", sys.argv[1])
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = (special, target.direct, target.strong, target.optimized)
    titles = label()
    assert type(titles) is tuple and len(titles) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in titles)
    saved = []
    previous = {}
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and tuple(batch) == ("ordinary", "adverse")
        assert batch == cases(seed)
        for name, payload in batch.items():
            assert payload != previous.get(name)
            previous[name] = payload
            expected, results = check(payload, methods)
            saved.append((expected, results))
            print(seed, name, len(payload[1]), "cells,", len(payload[2]), "batches,",
                  len(expected), "frames,", len(payload[2]) * len(expected), "pairs")
    for payload in edges():
        saved.append(check(payload, methods))
    assert saved[4][0][0][0] == (7, 12) and saved[4][0][1][0] == (7, 18)
    assert all(reply == expected for expected, replies in saved for reply in replies)
    print("All", len(saved), "jobs matched exactly across four methods.")


if __name__ == "__main__":
    main()
