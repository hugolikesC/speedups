"""One-shot counts of choices in nested ranges, with no enumeration at scale."""

from math import comb


def _falling(value, length, start=0):
    """Build a tuple expression for a product of consecutive decreasing factors."""
    term = value if start == 0 else ("-", value, start)
    for offset in range(start + 1, start + length):
        term = ("*", term, ("-", value, offset))
    return term


def cases():
    a, b, c, d, e = (("var", i) for i in range(5))

    # The decreasing order is forced once the five positions are chosen.
    n = 10**15
    strict = (
        "five-strict",
        ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1)),
        1,
        comb(n, 5),
    )

    # e, d+1, c+2, b+3, a+4 increase strictly. Five labelled markers below
    # e occupy the first five of ten slots, with 5! possible assignments.
    n = 10**12 + 73
    weak = (
        "weak-tail",
        ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1)),
        _falling(e, 5),
        120 * comb(n + 4, 10),
    )

    # The four anchors d, c, b+1, a+1 have three gaps. Choose 1, 2, 3
    # labelled markers in those gaps, respectively, and negate each score.
    n = 10**15 - 1
    gap1 = ("+", ("-", c, d), -1)
    gap2 = ("-", b, c)
    gap3 = ("-", ("-", a, b), 1)
    mixed = (
        "marked-gaps",
        ((n,), (0, 1), (1, 0, 1), (0, 0, 0, 1)),
        ("*", ("*", -1, gap1), ("*", _falling(gap2, 2), _falling(gap3, 3))),
        -12 * comb(n + 1, 10),
    )

    # Below a, the first branch chooses a triple and the second a quartet
    # with its two lowest elements labelled. Classify by union size k.
    # Pick the triple from the union and then its 7-k shared members.
    n = 2**49 - 3
    fork = (
        "overlap-arms",
        ((n,), (0, 1), (0, 0, 1), (0, 1, 0, 0), (0, 0, 0, 0, 1)),
        ("*", c, _falling(e, 2)),
        2 * sum(comb(k, 3) * comb(3, 7 - k) * comb(n, k + 1) for k in range(4, 8)),
    )

    # A triple from two fixed slots and trays of eight touches one, two
    # or three trays. For specific trays the counts are C(10,3), then
    # C(18,3)-2*C(10,3), then 8^3. The two slots below b can swap.
    n = 10**14 + 27
    trays = (
        "eight-packs",
        ((n,), (2, 8)),
        _falling(b, 2),
        2 * (120 * comb(n, 2) + 576 * comb(n, 3) + 512 * comb(n, 4)),
    )

    # Picking seven ordered positions below c gives 7! times a choice of
    # eight. Two applications of Pascal's summation identity leave corners.
    n = 10**15
    grid = (
        "shifted-grid",
        ((2,), (3, 0), (n, 1, 1)),
        ("*", -1000000, _falling(c, 7)),
        -1000000 * 5040 * (
            comb(n + 5, 10) - comb(n + 3, 10) - comb(n + 2, 10) + comb(n, 10)
        ),
    )

    # Adjacent products telescope. The negative endpoint (-1)...(-8)
    # contributes 8! and cannot be dropped as an ordinary zero count.
    n = 10**12 + 1
    boundary = (
        "lower-endpoint",
        ((n,),),
        ("-", _falling(a, 8), _falling(a, 8, 1)),
        40320 * (comb(n - 1, 8) - 1),
    )

    # Only (3, 2, 1, 0) reaches the final loop, whose stop is then zero.
    empty = (
        "empty-last",
        ((4,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 8)),
        ("-", 774531, ("*", e, e)),
        0,
    )
    return strict, weak, mixed, fork, trays, grid, boundary, empty
