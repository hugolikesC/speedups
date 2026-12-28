"""Compare complete prefix responses with an independent space-left simulation."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

import workloads


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def reference(payload):
    tag, initial, events = payload
    require(tag == "wrap" and type(initial) is tuple and type(events) is tuple, "shape")
    require(all(type(x) is int and 0 <= x <= 40 for x in initial), "width")
    plan = list(initial)
    out = []
    for event in events:
        if type(event) is tuple:
            i, width = event
            require(type(i) is int and 0 <= i < len(plan), "edit")
            require(type(width) is int and 0 <= width <= 40, "new width")
            plan[i] = width
            continue
        require(type(event) is int and 0 <= event <= len(plan), "prefix")
        shelf, free = 0, 40
        for i in range(event):
            width = plan[i]
            need = width if free == 40 else width + 1
            if width == 0 or need > free:
                shelf += 1
                free = 40 - width
            else:
                free -= need
        out.append((shelf, 40 - free))
    return tuple(out)


def check(implementations, payload):
    expected = reference(payload)
    for method in implementations:
        got = method(payload)
        valid = type(got) is tuple and all(
            type(pair) is tuple and len(pair) == 2 and
            type(pair[0]) is int and type(pair[1]) is int for pair in got)
        require(valid and got == expected, (method.__name__, payload, expected, got))
    return expected


def edge_cases():
    yield "wrap", (), ()
    yield "wrap", (), (0, 0)
    yield "wrap", (40, 0, 0, 1), ((3, 40), (0, 0))
    yield "wrap", (20, 19, 0, 0, 40), (2, (1, 20), 2, 3, 4, 5, 0, 2, 2)
    # Partial repairs before and after the replay limit and block boundaries.
    yield "wrap", (9,) * 65, (
        65, (0, 36), (16, 0), (31, 40), 0, 11, 12, 13, 15, 16, 17,
        (15, 0), (16, 9), 32, 31, 64, 65, (64, 0), (64, 9), 65, 1)
    yield "wrap", (10,) * 32, (
        32, (0, 0), (1, 40), 16, 32, (0, 10), (1, 10), 32, (15, 0), 32)
    # Equal occupancy throughout the suffix, but one extra shelf forever.
    yield "wrap", (9,) * 64, (64, (0, 19), (1, 19), (2, 19), (3, 19), 64)
    for initial in product((0, 1, 19, 20, 40), repeat=3):
        yield "wrap", initial, (3, (0, 20), 1, (1, 19), 2, 3, (2, 0),
                                3, 0, (0, initial[0]), (2, initial[2]), 3, 1)


def mixed(seed):
    rng = Random(seed)
    for n in (1, 11, 12, 13, 15, 16, 17, 31, 32, 33, 95, 128, 157):
        initial = tuple(int(41 * rng.random()) for _ in range(n))
        events = [n]
        for _ in range(80):
            if rng.random() < 0.6:
                events.append((int(n * rng.random()), int(41 * rng.random())))
            else:
                events.append(int((n + 1) * rng.random()))
        events.extend((0, n, n))
        yield "wrap", initial, tuple(events)


def main(path):
    spec = spec_from_file_location("target_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = (workloads.special, target.direct, target.strong, target.optimized)
    labels = workloads.label()
    require(type(labels) is tuple and len(labels) == 2 and
            all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels),
            "labels")
    originals = {}
    saved = []
    for seed in (1, 2):
        jobs = workloads.cases(seed)
        require(type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse"), "keys")
        require(jobs == workloads.cases(seed), "repeatability")
        for name, payload in jobs.items():
            require(type(payload) is tuple and len(repr(payload)) < 2**20, "payload")
            require(originals.get(name) != payload, "seed variation")
            originals[name] = payload
            answers = check(methods, payload)
            saved.append((workloads.special(payload), answers))
            reads = len(answers)
            print(seed, name, len(payload[1]), "widths,", len(payload[2]) - reads,
                  "edits,", reads, "reads,", len(repr(payload)), "bytes")
    extra = 0
    for group in (edge_cases(), mixed(1), mixed(2)):
        for payload in group:
            check(methods, payload)
            extra += 1
    require(all(old == expected for old, expected in saved), "saved response")
    print("four workloads and", extra, "additional cases passed")


if __name__ == "__main__":
    main(sys.argv[1])
