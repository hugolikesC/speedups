"""Check complete immutable outputs against a direct redraw."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(want, got):
    if type(want) is not type(got):
        raise AssertionError((type(want).__name__, type(got).__name__))
    if type(want) is tuple:
        if len(want) != len(got):
            raise AssertionError((len(want), len(got)))
        for x, y in zip(want, got):
            same(x, y)
    elif want != got:
        raise AssertionError((want, got))


def edges():
    for kind in ("caption", "parcel", "booking"):
        yield kind + " empty", (kind, (), (), ())
    yield "empty ranges", ("booking", (), ((0, 0, 1, 1),), ())
    yield "no words", ("caption", (), ((1, ()),), ())
    yield "already delivered", ("parcel", (), ((-1, -30),), ())
    yield "no watchers", ("booking", (3,), (), ((0, 4), (0, 4)))
    yield "same arrival new route", (
        "parcel", ((1, -4, 1), (3, 2, 5), (3, 2, 5), (-1, 30, 3), (1, 0, 0)),
        ((0, 0), (4, -5), (0, 6), (-1, 5)),
        ((0, (2, -4, 1)), (2, (3, 38, 8)), (3, (-1, -5, 0)),
         (4, (-1, 10, 1)), (1, (3, 20, 17)), (2, (1, 2, 2)),
         (0, (-1, 1, 1)), (1, (-1, 4, 3)), (0, (2, 1, 1))))
    yield "long integers", (
        "parcel", ((1, -2**64, 2**80), (-1, 2**82, 15)),
        ((0, -2**72), (0, 2**90), (1, 2**82)),
        ((1, (-1, 0, 15)), (0, (1, 0, 0)), (0, (1, 0, 0))))
    yield "literal addition", (
        "parcel", ((1, 1, 1), (-1, 0, 2)), ((0, 2**54), (1, -2)),
        ((1, (-1, 0, 1.0)), (0, (1, 0.5, 1.25)), (1, (-1, 0, 1))))
    yield "empty oversized and repeated", (
        "caption", (1, 6, 2, 8), ((7, (0, 1, 0, 0, 2)), (0, (0,)), (4, ()),
                                 (9, (1, 0, 0, 2, 0)), (8, (1, 2))),
        ((0, 9), (0, 4), (3, 1), (0, 2), (0, 9), (0, 1), (0, 1),
         (2, 10), (0, 4), (2, 2), (0, 1), (1, 2), (0, 5)))
    yield "fractional widths", (
        "caption", (2, 5), ((6, (0, 1, 0)), (8, (0, 1)), (1, (1,))),
        ((0, 0.5), (0, 1), (1, 2.25), (0, 2.5)))
    yield "duration arithmetic", (
        "booking", (2, 2, 2), ((0, 3, 1, 2.0), (0, 3, 1, 1.5)), ())
    yield "changing witnesses", (
        "booking", (3, 0, 0, 3, 3, 3, 3, 3),
        ((0, 8, 3, 3), (0, 6, 2, 2), (1, 8, 3, 4), (4, 7, 4, 8)),
        ((2, 3), (1, 3), (0, 1), (3, 0), (4, 1), (4, 1), (0, 4), (1, 2)))

    # All binary tables in one sequence, then undo the updates in reverse.
    rows = tuple((a, b, 1, width) for a in range(6) for b in range(a, 6)
                 for width in range(1, 7))
    changes = []
    previous = 0
    for tick in range(1, 32):
        bits = tick ^ (tick >> 1)
        bit = (bits ^ previous).bit_length() - 1
        changes.append((bit, (bits >> bit) & 1))
        previous = bits
    undo = [(i, 1 - v) for i, v in reversed(changes)]
    yield "all five slot masks", ("booking", (0,) * 5, rows, tuple(changes + undo))

    pairs = tuple((lim, words) for words in product((0, 1), repeat=4)
                  for lim in range(1, 9))
    yield "all four word binary captions", (
        "caption", (1, 2), pairs, ((0, 9), (0, 5), (0, 3), (0, 2), (0, 4),
                                   (0, 6), (0, 8), (0, 7), (1, 1), (1, 9), (1, 4)))

    rows = tuple((6 + n, (0, 1, 2, 0, 3, 1, 0, 2)) for n in range(15))
    order = (14, 5, 8, 4, 11, 9, 7, 2, 6, 3, 12, 1, 10, 13)
    yield "interior break changes", (
        "caption", (1, 2, 3, 1), rows, tuple((0, w) for w in order + order[::-1]))


def families():
    legs = tuple((i + 1, 0, 1) for i in range(127)) + ((-1, 0, 1),)
    yield "shared tails", ("parcel", legs, tuple((0, j) for j in range(32)),
                           tuple((127, (-1, 0, t)) for t in range(2, 14)))
    yield "sparse blockers", ("booking", (0,) * 256,
                              tuple((0, 256, p, 16) for p in range(1, 17)),
                              tuple((i, 16) for i in range(15)))
    rows = tuple((5000 + j, (0, 1, 2, 0) * 12) for j in range(24))
    yield "interior widths", ("caption", (1, 3, 2), rows,
                              ((0, 50),) + tuple((0, x) for x in range(2, 34)))
    yield "increasing widths", ("caption", (1, 3, 2), rows,
                                tuple((0, x) for x in range(2, 35)))
    yield "many short lines", ("caption", (1, 3, 2),
                               tuple((13 + j, words) for j, (_, words) in enumerate(rows)),
                               tuple((0, x) for x in range(2, 35)))
    yield "dense winners", ("booking", (20,) * 64,
                            tuple((0, 64, p, 48) for p in range(1, 21)),
                            tuple((0, x) for x in (0, 20) * 6))
    yield "alternating tails", (
        "parcel", ((1, 0, 1),) + tuple((i + 1 if i % 16 else -1, 0, 2)
                                       for i in range(1, 33)), ((0, 3),),
        tuple((0, (n, 0, 1)) for n in (17, 1) * 8))


def structural_counts(job, frames):
    """Derive selected work counts from the inputs and direct answers."""
    kind, initial, rows, edits = job
    if kind == "parcel":
        # All reachable legs are composed once, regardless of path sharing.
        visited = set()
        visits = 0
        for leg, _ in rows:
            while leg != -1:
                visits += 1
                visited.add(leg)
                leg = initial[leg][0]
        return "initial leg visits / distinct legs", visits, len(visited)

    if kind == "booking":
        # Count installed dependencies before the first edit.
        if any(type(length) is not int for _, _, _, length in rows):
            return "duration type check",
        prefix = witnesses = 0
        for (a, b, people, length), winner in zip(rows, frames[0]):
            if a + length > b:
                continue
            prefix += (b if winner is None else winner + length) - a
            while a + length <= b:
                if a == winner:
                    witnesses += length
                    break
                rightmost = max(i for i in range(a, a + length) if initial[i] < people)
                witnesses += 1
                a = rightmost + 1
        return "initial prefix / witness registrations", prefix, witnesses

    if not all(type(x) is int for x in initial) or any(type(v) is not int for _, v in edits):
        return "literal numeric fallback",
    # Charge one full layout per dependent row on a novel visible width.
    # Deduct certified intervals and stable edits confined to a final line.
    active = None
    cells = list(initial)
    layouts = len(rows)
    saved = 0
    for step, (index, value) in enumerate(edits):
        old = cells[index]
        cells[index] = value
        affected = [j for j, (_, words) in enumerate(rows) if index in words]
        if old == value or not affected:
            continue
        if active != index:
            active = index
            known = {old: frames[step]}
            anchors = {old}
        if value not in known:
            layouts += len(affected)
            base = frames[step]
            low = old
            high = None
            if min(anchors) < value < max(anchors):
                low = max(x for x in anchors if x < value)
                base = known[low]
                high = known[min(x for x in anchors if x > value)]
            for j in affected:
                cuts = base[j][0]
                if high is not None and cuts == high[j][0]:
                    saved += 1
                    continue
                words = rows[j][1]
                start = cuts[-1] if cuts else 0
                if index in words[:start] or (start and words[start] == index and value < low):
                    continue
                # With earlier decisions fixed, unchanged breaks are exactly
                # the successful last-line test (including a single word).
                saved += cuts == frames[step + 1][j][0]
            if len(anchors) >= len(rows) + 2:
                anchors = {min(anchors), max(anchors)}
            anchors.add(value)
            known[value] = frames[step + 1]
    return "whole-row layouts, exact cache / proofs", layouts, layouts - saved


def main():
    if len(argv) != 3:
        raise SystemExit("Supply the trial and competitor modules in that order.")
    trial = load("display", argv[1])
    rival = load("other", argv[2])
    methods = (trial.strong, trial.optimized, rival.competitor, improved)
    jobs = []
    for seed in (1, 2):
        jobs.extend((str(seed) + " " + name, data) for name, data in trial.cases(seed).items())
    jobs.extend(edges())
    jobs.extend(families())
    failures = 0
    frames = 0
    for label, job in jobs:
        expected = trial.direct(job)
        assert len(expected[0]) == 1 + len(job[-1])
        frames += len(expected[0])
        for method in methods:
            try:
                same(expected, method(job))
            except Exception as exc:
                failures += 1
                print("FAIL", label, method.__name__, type(exc).__name__, str(exc))
        changes = sum(a != b for a, b in zip(expected[0], expected[0][1:]))
        print(label, len(expected[0]), "frames,", changes, "changed,",
              *structural_counts(job, expected[0]))
    print(len(jobs), "jobs,", frames, "frames per method,", failures, "failures")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
