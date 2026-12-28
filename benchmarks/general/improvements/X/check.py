"""Compare complete ordered replies from two trusted files and the new solver."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
from sys import argv

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(left, right):
    if type(left) is not type(right):
        return False
    if type(right) is tuple:
        return len(left) == len(right) and all(exact(a, b) for a, b in zip(left, right))
    return left == right


def checks():
    top = 2**256 - 1
    bounds = (0, 1, 2, 3, 4, 5, top-1, top)
    grid = tuple(product(bounds, repeat=2))
    for op, data in (("pages", (2, ())), ("jobs", ()), ("pulses", ())):
        yield op, data, ()
        yield op, data, grid
    for op, data in (("pages", (1, (0, 3))), ("jobs", ((0, 1),)), ("pulses", (7,))):
        yield op, data, ()

    for words in ((), (0,), (0, 0, 0), (top, 0, 0, 3, top), (0, 7, 0, 1, 2)):
        yield "pages", (top, words), grid
    for jobs in (((0, 0),)*8, ((0, 4), (3, 0), (0, 0), (2, 1)),
                 ((top, 0), (1, top), (top, top), (0, 1))):
        yield "jobs", jobs, grid
    yield "pulses", (top, 0, top-1, 2, 3, top, top), grid

    # All three classes for either ordered or overlapping thresholds.
    small = tuple(product(range(3), repeat=2))
    for length in range(7):
        for values in product(range(3), repeat=length):
            yield "pulses", values, small
            if length <= 4:
                yield "pages", (1, values), small
    for jobs in product(((0, 0), (1, 0), (0, 1), (1, 1), (2, 2)), repeat=3):
        yield "jobs", jobs, grid

    # Alternate two layouts, then exceed the number of remembered layouts.
    presets = ((8, 3), (12, 5))*32
    yield "pages", (1, (1,)*96), presets
    sweep = tuple((i, i % 11) for i in range(1, 75))
    yield "pages", (2, (1,)*100), sweep + sweep[::-1] + presets
    # The two affordable sets are disjoint. Every budget changes both sets.
    limits = tuple((j, 128-j) for j in range(1, 128))
    opposed = tuple((i, 129-i) for i in range(1, 129))
    yield "jobs", opposed, limits
    yield "jobs", opposed + ((0, 0), (1, 1)), limits + limits[::-1]
    # Vary rearming while the reported starts stay fixed.
    yield "pulses", (100, 8, 7, 6, 5, 4, 3, 2, 1, 100), tuple((r, 50) for r in range(8, 0, -1))
    yield "pulses", tuple(range(256)), tuple((i//2, i) for i in range(128))
    yield "pulses", tuple(range(300)), tuple((0, i) for i in range(300)) + ((0, 3),)
    yield "pulses", (9,)*1024, ((9, 9),)
    # Above the mask budget, test the linear-space paths.
    yield "pulses", (2, 4, 6, 0, 4)*600, ((3, 5), (2, 4), (4, 1), (4, 4), (0, 0))
    yield "jobs", ((3, 1), (1, 3))*1500, ((2, 2), (1, 3), (3, 1), (5000, 25))
    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(10):
            jobs = tuple((rng.randrange(12), rng.randrange(16)) for _ in range(42))
            budgets = tuple((rng.randrange(130), rng.randrange(160)) for _ in range(75))
            yield "jobs", jobs, budgets + budgets[::-1]
            words = tuple(rng.randrange(65) for _ in range(52))
            yield "pages", (rng.randrange(1, 50), words), budgets
            yield "pulses", words, budgets


def main(original_path, competitor_path):
    trial = load("source_trial", original_path)
    rival = load("challenge_trial", competitor_path)
    methods = (trial.strong, trial.optimized, rival.competitor, improved)
    totals = {"pages": [0, 0], "jobs": [0, 0], "pulses": [0, 0]}

    def verify(payload, tag):
        op, _, requests = payload
        expected = trial.direct(payload)
        saved = []
        for method in methods:
            result = method(payload)
            if not exact(result, expected):
                raise AssertionError((tag, op, method.__name__, "complete reply mismatch",
                                      requests, expected, result))
            saved.append(result)
        totals[op][0] += 1
        totals[op][1] += len(requests)
        return expected, saved

    held = []
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            held.append(verify(payload, (seed, name)))
    for number, payload in enumerate(checks()):
        verify(payload, number)
    for expected, saved in held:
        assert all(exact(result, expected) for result in saved)
    for kind, (jobs, requests) in totals.items():
        print(kind, jobs, "payloads", requests, "ordered requests per method")
    print("Full replies and types agree across all five methods.")


if __name__ == "__main__":
    main(*argv[1:])
