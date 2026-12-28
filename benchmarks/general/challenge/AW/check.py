"""Replay with the path to the reviewed trial.py as the sole argument."""

import importlib.util
from itertools import product
import sys

from competitor import competitor


def load_trial(path):
    spec = importlib.util.spec_from_file_location("submitted_trial", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require_ids(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for actual, want in zip(result, expected):
        assert type(actual) is tuple and all(type(i) is int for i in actual)
        assert actual == want


def test(trial, job):
    expected = trial.direct(job)
    reply = competitor(job)
    for result in (reply, trial.strong(job), trial.optimized(job)):
        require_ids(result, expected)
    return reply, expected


def generated(trial):
    saved = []
    for seed in (1, 2):
        for kind, rows, requests in trial.cases(seed).values():
            for queries in (requests, requests[::-1], requests[:1], (),
                            ((-1, 4), (2, 0), (3, 1), (2, 8), (3, 1), (10**25, 10**25))):
                saved.append(test(trial, (kind, rows, queries)))
    for answer, expected in saved:
        require_ids(answer, expected)
    return len(saved)


def edge_rows(trial):
    # Enumerate small mixtures, including dominated and repeated offers.
    options = ((1, 2), (2, 5), (4, 6), (5, 8), (8, 13))
    offers = tuple((n, packs) for n in range(1, 15)
                   for count in (1, 2, 3) for packs in product(options, repeat=count))
    roads = tuple(tuple(tuple(flat[i:i + w]) for i in range(0, len(flat), w))
                  for h, w in ((1, 1), (1, 3), (3, 1), (2, 2), (2, 3), (3, 2))
                  for flat in product((1, 2, 6), repeat=h * w))
    texts = tuple((width, " ".join("q" * n for n in lengths))
                  for width in (12, 13, 21, 32)
                  for count in range(1, 6)
                  for lengths in product((1, 5, 12), repeat=count))
    for kind, rows in (("packs", offers), ("roads", roads), ("text", texts)):
        # Check every row without depending on any quota being exhausted.
        caps = tuple((i, len(rows)) for i in range(-1, 33))
        test(trial, (kind, rows, caps))
        test(trial, (kind, (), caps))
        test(trial, (kind, rows, ((7, 0), (0, 0))))
        for i in range(0, len(rows), 31):
            chunk = rows[i:i+31]
            test(trial, (kind, chunk, ((1, 1), (9, 3), (2, 2), (3, 5),
                                       (0, 8), (4, 2), (2, 0), (13, 4))))
    return len(offers), len(roads), len(texts)


if __name__ == "__main__":
    submitted = load_trial(sys.argv[1])
    print(generated(submitted), "generated and permuted jobs passed")
    print("Additional supplier, grid and text rows passed", edge_rows(submitted))
