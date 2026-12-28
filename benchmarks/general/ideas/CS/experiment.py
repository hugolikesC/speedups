"""Adaptive conjunctions with at most one extra check per input row."""

from itertools import islice
from random import Random


BLOCK = 512
PILOT = 32


def _append(checks, rows, mask):
    for row in rows:
        for check in checks:
            if not check(row):
                mask.append(False)
                break
        else:
            mask.append(True)


def direct(checks, rows):
    """Return the conjunction on each row, using the given order."""
    mask = []
    _append(checks, rows, mask)
    return mask


def _sweep(checks, hits):
    """Minimize worst-case pilot calls subject to delaying each slot by <= 1."""
    order = list(checks)
    credit = swaps = 0
    leader = hits[-1]
    for i in range(len(order) - 2, -1, -1):
        # The largest count in the processed suffix is now at position i+1.
        if hits[i] < leader:
            order[i], order[i + 1] = order[i + 1], order[i]
            credit += leader - hits[i]
            swaps += 1
        else:
            leader = hits[i]
    return order, credit, swaps


def _learn(checks, pilot, mask, audit):
    hits = [0] * len(checks)
    passed = 0
    for row in pilot:
        for i, check in enumerate(checks):
            if not check(row):
                hits[i] += 1
                mask.append(False)
                break
        else:
            passed += 1
            mask.append(True)

    order = checks
    credit = swaps = 0
    if passed + hits[0] < PILOT:
        order, credit, swaps = _sweep(checks, hits)
    if audit is not None:
        audit.append((hits, passed, credit, swaps))
    return order if credit >= PILOT else checks


def adaptive(checks, rows, audit=None):
    """Same ordered mask as direct for pure, total, independent checks.

    Pass two finite sequences. Optional audit is an empty list for diagnostics.
    """
    m, n = len(checks), len(rows)
    if n < 4 * PILOT or not 2 <= m <= BLOCK:
        return direct(checks, rows)
    mask = []
    stream = iter(rows)
    for start in range(0, n, BLOCK):
        size = min(n - start, BLOCK)
        if size < 4 * PILOT:
            _append(checks, stream, mask)
            break
        order = _learn(checks, islice(stream, PILOT), mask, audit)
        _append(order, islice(stream, size - PILOT), mask)
    return mask


# Everything below is demonstration code.
def _field(i):
    return lambda row: row[i] > 0


def _plane(a, b):
    return lambda p: a * p[0] + b * p[1] <= 50


def _absent(mark):
    return lambda text: mark not in text


def examples():
    rng = Random(7)
    n = 4096

    # Find meeting slots. Eleven colleagues often share a calendar conflict.
    staff = tuple(_field(i) for i in range(12))
    rows = []
    for _ in range(n):
        u = rng.random()
        busy = set()
        if u < .48:
            busy.update(range(11))
        elif u < .84:
            busy.add(11)
        elif u < .94:
            busy.add(int(12 * rng.random()))
        rows.append(tuple(int(i not in busy) for i in range(12)))
    yield "calendar", staff, rows

    # Convex clipping. The point cloud moves between groups of adjacent edges.
    normals = ((5, 0), (4, 3), (3, 4), (0, 5), (-3, 4), (-4, 3),
               (-5, 0), (-4, -3), (-3, -4), (0, -5), (3, -4), (4, -3))
    planes = tuple(_plane(a, b) for a, b in normals)
    centers = ((2, -14), (-13, -5), (4, 12), (9, -10))
    points = []
    for i in range(n):
        x, y = centers[(i // 780) % len(centers)]
        points.append((x + int(17 * rng.random()) - 8, y + int(17 * rng.random()) - 8))
    yield "clip", planes, points

    # Decide which text fields can be exported verbatim to a restricted format.
    marks = tuple('|;<>[]{}:=#"\t\r\n,')
    fields = ("alpha", "item, unit", "part, qty", '"area, zone"', "a\r\nb", "x:=y")
    texts = [fields[int(len(fields) * rng.random())] for _ in range(n)]
    yield "export", tuple(map(_absent, marks)), texts

    tests = tuple(_field(i) for i in range(16))
    good = (1,) * 16
    early = (0,) + good[1:]
    late = good[:-1] + (0,)
    yield "pass", tests, [good] * n
    yield "drift", tests, ([late] * PILOT + [early] * (BLOCK - PILOT)) * (n // BLOCK)

    # Last check inspects 100 cells. Only the very last can fail.
    wide = tests[:-1] + (lambda r: all(r[j] > 0 for j in range(15, 115)),)
    yield "skew", wide, (
        [(0,) + (1,) * 114] + [(1,) * 114 + (0,)] * 3
    ) * (n // 4)


def _counted(checks):
    calls = [0] * len(checks)

    def wrap(i, check):
        def counted(row):
            calls[i] += 1
            return check(row)
        return counted

    return tuple(wrap(i, check) for i, check in enumerate(checks)), calls


def main():
    print("case rows slots true direct adaptive pilots indexed rejects sweeps swaps used credit")
    for name, checks, rows in examples():
        original, before = _counted(checks)
        candidate, after = _counted(checks)
        audit = []
        expected = direct(original, rows)
        actual = adaptive(candidate, rows, audit)
        assert actual == expected and len(actual) == len(rows)
        indexed = rejects = sweeps = swaps = used = credit = 0
        for hits, passed, gain, moves in audit:
            indexed += passed * len(hits) + sum(i * h for i, h in enumerate(hits, 1))
            rejects += sum(hits)
            sweeps += passed + hits[0] < PILOT
            swaps += moves
            used += gain >= PILOT
            credit += gain if gain >= PILOT else 0
        print(name, len(rows), len(checks), sum(actual), sum(before), sum(after),
              len(audit), indexed, rejects, sweeps, swaps, used, credit)
        if name == "skew":
            print("skew cell comparisons", sum(before) + 99 * before[-1],
                  sum(after) + 99 * after[-1])


if __name__ == "__main__":
    main()
