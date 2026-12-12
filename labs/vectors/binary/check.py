"""Differential checks against unpacked coordinates and exact rationals."""

from fractions import Fraction
from math import isclose, sqrt
from random import Random

if __package__:
    from .index import BinaryIndex
else:
    from index import BinaryIndex


def reference(rows, q, metric):
    result = []
    for i, row in enumerate(rows):
        c = sum(x*y for x, y in zip(row, q, strict=True))
        if metric == "dot":
            key = score = c
        else:
            den = sum(x*x for x in q)*sum(y*y for y in row)
            key = Fraction(c*c, den or 1)
            score = c/sqrt(den) if den else 0.
        result.append((key, i, score))
    result.sort(key=lambda t: t[0], reverse=True)
    return [(i, s) for _, i, s in result]


def bits(x, d):
    return [(x >> j) & 1 for j in range(d)]


def compare(masks, d, queries):
    rows = [bits(x, d) for x in masks]
    packed = BinaryIndex(masks, dimension=d)
    dense = BinaryIndex(iter(rows), dimension=d if not rows else None)
    assert len(dense) == len(packed) == len(masks)
    assert dense.dimension == packed.dimension == d
    checks = 0
    for query in queries:
        q = bits(query, d)
        for metric in ("cosine", "dot"):
            expected = reference(rows, q, metric)
            for k in (0, 1, 3, 10, len(rows), len(rows)+1):
                got = packed.search(q, k, metric)
                assert got == dense.search(query, k, metric)
                assert len(got) == min(k, len(rows))
                for (i, s), (j, t) in zip(got, expected[:k], strict=True):
                    assert i == j and isclose(s, t, rel_tol=1e-15)
                checks += 1
    return checks


def main():
    if not __debug__:
        raise RuntimeError("assertions must be enabled")
    rng = Random(314159)
    checks = 0
    for d in range(1, 8):
        rows = list(range(1 << d))
        rng.shuffle(rows)
        checks += compare(rows, d, range(1 << d))
    checks += compare([], 5, [0, 1, 31])
    checks += compare([0, 0, 0], 5, [0, 1, 31])
    checks += compare([0, 9, 5, 3, 3, 6, 0], 4, range(16))
    for d in (29, 30, 31, 63, 64, 65, 257, 769):
        rows = [rng.getrandbits(d) for _ in range(31)]+[0, (1 << d)-1]
        checks += compare(rows*2, d, [rng.getrandbits(d) for _ in range(4)])
    # Nontrivial cosine tie. The earlier row has smaller overlap.
    x = BinaryIndex([1, 15], dimension=4)
    assert [i for i, _ in x.search(3)] == [0, 1]
    assert x.search(3, metric="dot") == [(1, 2), (0, 1)]
    # Consecutive numerator products force an exact, almost invisible win.
    m = 1 << 19
    d = 2*m+3
    q = (1 << (m+1))-1
    best = (1 << (2*m))-1-(1 << m)
    other = (1 << d)-1
    assert m*m*(2*m+3) - (m+1)**2*(2*m-1) == 1
    y = BinaryIndex([other, best], dimension=d)
    assert y.search(q, 1)[0][0] == 1
    assert [i for i, _ in y.search(q, 2)] == [1, 0]
    assert y.search(q, 1, "dot") == [(0, m+1)]
    z = BinaryIndex(([1., 0.], bytes([0, 1]), iter([True, False])))
    assert z.search(1, 3, "dot") == [(0, 1), (2, 1), (1, 0)]
    for invalid in (lambda: BinaryIndex([1]), lambda: BinaryIndex([]),
                    lambda: BinaryIndex([[]]), lambda: BinaryIndex([0], dimension=0),
                    lambda: BinaryIndex([[0], 1]), lambda: BinaryIndex([[0], [0, 1]]),
                    lambda: BinaryIndex([[0.25]]), lambda: BinaryIndex([[float("nan")]]),
                    lambda: BinaryIndex([b"\x01\x20"]), lambda: BinaryIndex([[2]]),
                    lambda: x.search(-1), lambda: x.search(16),
                    lambda: x.search([1, 1]), lambda: x.search(1, -1),
                    lambda: x.search(1, 1.5), lambda: x.search(0, metric="bad")):
        try:
            invalid()
        except (ValueError, TypeError):
            continue
        raise AssertionError("invalid argument accepted")
    print(f"PASS {checks} rational-reference comparisons in both layouts, "
          "exact ties, near-ties and invalid inputs")


if __name__ == "__main__":
    main()
