"""Small exhaustive tests of the bound and differential checks at batch edges."""

from itertools import permutations, product

from experiment import BLOCK, PILOT, _counted, _field, _sweep, adaptive, direct


def calls(order, row):
    for i, slot in enumerate(order, 1):
        if not row[slot]:
            return i
    return len(order)


def score(order, hits):
    return sum(i * hits[slot] for i, slot in enumerate(order, 1))


def verify_sweep():
    plans = vectors = 0
    for m in range(1, 7):
        original = tuple(range(m))
        feasible = [p for p in permutations(original)
                    if all(i <= slot + 1 for i, slot in enumerate(p))]
        rows = list(product((False, True), repeat=m))
        for hits in product(range(3), repeat=m):
            order, gain, swaps = _sweep(original, hits)
            assert tuple(order) in feasible and 0 <= swaps < m
            assert score(order, hits) == min(score(p, hits) for p in feasible)
            assert gain == score(original, hits) - score(order, hits)
            assert gain >= 0
            plans += 1
            for row in rows:
                assert calls(order, row) <= calls(original, row) + 1
                vectors += 1
    print("histograms", plans, "plan/vector pairs", vectors)


def verify_replay():
    # Every ordered triple of four-check truth vectors, including repetitions.
    slots = tuple(range(4))
    trials = 0
    for rows in product(product((False, True), repeat=4), repeat=3):
        hits = [0] * 4
        for row in rows:
            if False in row:
                hits[row.index(False)] += 1
        order, gain, _ = _sweep(slots, hits)
        saved = sum(calls(slots, row) - calls(order, row) for row in rows)
        assert saved >= gain
        trials += 1
    print("pilot replay cases", trials)


def verify_api():
    trials = 0
    for m in (0, 1, 2, 7, BLOCK, BLOCK + 1):
        tests = tuple(map(_field, range(m)))
        yes = (1,) * m
        no = yes[:-1] + (0,) if m else yes
        for n in (0, 1, 127, 128, 511, 512, 513, 639, 640, 1025):
            rows = [no if i % 5 else yes for i in range(n)]
            checks, before = _counted(tests)
            expected = direct(checks, rows)
            checks, after = _counted(tests)
            audit = []
            assert adaptive(checks, rows, audit) == expected == [all(r) for r in rows]
            assert sum(after) <= sum(before) + n - len(audit) * PILOT
            if m < 2 or m > BLOCK or n < 4 * PILOT:
                assert audit == [] and before == after
            trials += 1

    # A small certified saving is declined. A repeated function is a valid slot.
    a, b = _field(0), _field(1)
    audit = []
    rows = [(1, 0)] + [(1, 1)] * (BLOCK - 1)
    tested, counts = _counted((a, a, b))
    assert adaptive(tested, rows, audit) == direct((a, a, b), rows)
    assert counts == [BLOCK] * 3
    assert audit == [([0, 0, 1], PILOT - 1, 2, 2)]

    # Hidden cover. The last check always rejects but is never reached.
    tests = tuple(map(_field, range(5)))
    rows = [tuple(int(i != j) for i in range(4)) + (0,) for j in range(4)] * 128
    audit = []
    tested, counts = _counted(tests)
    assert adaptive(tested, rows, audit) == [False] * len(rows)
    assert audit == [([8, 8, 8, 8, 0], 0, 0, 0)]
    assert sum(counts) == 1280
    reordered, counts = _counted(tests[-1:] + tests[:-1])
    assert direct(reordered, rows) == [False] * len(rows)
    assert sum(counts) == 512
    print("boundary cases", trials, "plus weak gain and hidden cover")


if __name__ == "__main__":
    verify_sweep()
    verify_replay()
    verify_api()
