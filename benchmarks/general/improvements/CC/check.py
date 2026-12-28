"""Compare two inspected replay modules with a bounded set of complete jobs."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import improved


def load(name, path):
    # The two reviewed sources define functions and literal tuples, with
    # only the original importing Random. Use trusted, inspected files.
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return type(a) is int and a == b


def examples():
    yield "origin", ("rail", (), (), ())
    yield "no arrivals", ("rail", ((), ()), (), ())
    yield "no goods", ("kits", (), (), ())
    yield "no patches", ("audio", ((1, 0), ()), (), ())
    yield "plain inventory", ("kits", (), (0, 1, 1), ((1, 0, 1), (1, 1, 0)))
    yield "back and forth", ("audio", ((1, 0), ((0, 1, 0),)),
                             (0,), ((0, 1, 0), (0, 0, 0), (0, 0, 1)))

    # Exhaust every word of up to three complete edits on small networks.
    circuits = (
        ("rail", (((0, 0),), ((1, 0), (1, 0))), (1,), 3),
        ("kits", ((0, 1, 0, 0),), (0, 1), 3),
        ("audio", ((0, 1), ((0, 1, 0), (1, 0, 1))), (1, 0), 2),
    )
    for kind, spec, flags, width in circuits:
        choices = tuple(product(range(len(flags)), range(2), range(width)))
        for size in range(4):
            for edits in product(choices, repeat=size):
                yield ("short", kind, edits), (kind, spec, flags, edits)
        unchanged = tuple((0, flags[0], j % width) for j in range(128))
        yield ("unchanged", kind), (kind, spec, flags, unchanged)
        yield ("repeated states", kind), (kind, spec, flags, choices * 20)

    flags = (1, 0, 1, 0, 0, 1, 0, 1, 0, 1, 0)
    rail = ((), ((0, 1),), ((2, 0), (2, 0)), ((1, 6), (3, 4), (0, 9)))
    kits = ((1, 4, 1, 4), (11, 2, 7, 10), (12, 12, 11, 11), (13, 2, 1, 3))
    audio = ((1, 0, 1, 0), ((1, 2, 8), (3, 2, 1), (1, 2, 8), (0, 3, 10)))
    for kind, spec, width in (("rail", rail, 5), ("kits", kits, 15), ("audio", audio, 4)):
        # Include unchanged spans, toggles and nontrivial partial final batches.
        all_edits = tuple((j % len(flags), (j ^ (j >> 3)) & 1, (7 * j + 3) % width)
                          for j in range(4113))
        for n in (0, 1, 7, 8, 9, 29, 30, 31, 63, 64, 65, 511, 512, 513,
                  4095, 4096, 4097, 4113):
            yield ("boundaries", kind, n), (kind, spec, flags, all_edits[:n])

    # A divergent cost between dense integer shifts and byte events.
    q = 12
    incoming = tuple((0, j) for j in range(q))
    alternating = tuple((0, 1 - (j & 1), 1) for j in range(1 << q))
    yield "growing controls", ("rail", (incoming,), (0,) * q, alternating)

    # Every edit changes a deep branch but observes only the rail origin.
    # A reverse search can answer without traversing a single edge.
    timetable = tuple(((j, j % len(flags)), (0, 0)) for j in range(192))
    edits = tuple((0, j & 1, 0) for j in range(1031))
    yield "adversarial shallow watches", ("rail", timetable, flags, edits)

    # All toggles are observable. Finish after a block with two unchanged edits.
    edits = tuple((0, j & 1, 1) for j in range(4096)) + ((0, 1, 1), (0, 1, 1))
    yield "alternating with carry", ("rail", (((0, 0),),), flags, edits)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: check.py trial.py competitor.py")
    original = load("source_trial", sys.argv[1])
    rival = load("source_competitor", sys.argv[2])
    methods = (original.strong, original.optimized, rival.competitor, improved)
    mismatches = []
    saved = []
    total = observations = 0

    def check(label, payload, save=False):
        nonlocal total, observations
        expected = original.direct(payload)
        for method in methods:
            actual = method(payload)
            if not same(expected, actual):
                mismatches.append((label, method.__name__))
                print("Mismatch", label, method.__name__)
            if save:
                saved.append((label, expected, actual))
        total += 1
        observations += len(payload[-1])

    for seed in (1, 2):
        for label, payload in original.cases(seed).items():
            check((seed, label), payload, True)
    for label, payload in examples():
        check(label, payload)
    for label, expected, actual in saved:
        if not same(expected, actual):
            mismatches.append(("saved", label))
    if mismatches:
        raise AssertionError((len(mismatches), mismatches[:5]))
    print("All five methods agreed on", total, "jobs with", observations, "edits.")
    print("Rechecked", len(saved), "saved outputs after all other jobs.")


if __name__ == "__main__":
    main()
