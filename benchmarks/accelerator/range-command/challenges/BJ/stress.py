"""Range totals where a missing second or fourth choice can erase a branch."""

from math import comb


def _stock(unit):
    total = 0
    for a in range(5):
        for b in range(8 * a):
            # The first and last margins are b and -2a.
            size = 2 * a + b + 1
            total += unit * (a + 1) * size * (b - 2 * a) // 2
    return total


def _kits():
    total = 0
    for c in range(3):
        for a in range(4):
            for b in range(a + 2):
                variants = (a + 1) * (b + 1) * (c + 1)
                for d in range(b + c):
                    # The final margin e-d runs from -d through a.
                    margins = (a + d + 1) * (a - d) // 2
                    total += variants * (d + 1) * margins
    return total


def _shifts():
    total = 0
    for u in range(6):
        for v in range(2 * u):
            for w in range(v + 2):
                size = 3 * v + w
                differences = size * w - comb(size, 2)
                total += (u - v) * differences - 2 * size
    return total


def cases():
    n = 10**15
    # Prior revision distances are triangular numbers. Archive spans
    # add two more prefix sums, each over a batch of n possible sizes.
    revisions = 12 * comb(n + 1, 3) - 5 * comb(n, 2)
    archive = 9 * (comb(2*n + 2, 5) - 2 * comb(n + 2, 5))
    # Every five selected dates span four gaps and any unselected
    # interior dates. Each six-date set contributes four such extras.
    review = 4 * comb(n + 1, 6) - 3 * comb(n, 5)
    return (
        (
            "closed-lanes",
            "sum((a+1)*(c+1)-b for a in range(n) for b in range(0) for c in range(8*a+8*b+cap))",
            {"n": n, "cap": 10**15},
            0,
        ),
        (
            "revision-fees",
            "sum(rate*(v-u)+credit for v in range(n) for u in range(v))",
            {"n": n, "rate": 12, "credit": -5},
            revisions,
        ),
        (
            "stock-bands",
            "sum((a+1)*(b-c)*unit for a in range(5) for b in range(8*a) for c in range(2*a+b+1))",
            {"unit": 1000000},
            _stock(1000000),
        ),
        (
            "stopped-press",
            "sum((q+1)*(u+1)*price for a in range(7) for b in range(a+1) "
            "for c in range(a+b+1) for q in range(0) for u in range(8*c+q+2))",
            {"price": -1000000},
            0,
        ),
        (
            "archive-spans",
            "sum(rate*(k-r) for i in range(n) for j in range(n) for k in range(i+j+1) for r in range(k))",
            {"n": n, "rate": 9},
            archive,
        ),
        (
            "review-dates",
            "sum((a-e)-rebate for a in range(n) for b in range(a) for c in range(b) "
            "for d in range(c) for e in range(d))",
            {"n": n, "rebate": 3},
            review,
        ),
        (
            "kit-margins",
            "sum((a+1)*(b+1)*(c+1)*(d+1)*(e-d) for a in range(4) for b in range(a+2) "
            "for c in range(3) for d in range(b+c) for e in range(d+a+1))",
            {},
            _kits(),
        ),
        (
            "shift-overlap",
            "sum((u-v)*(w-x)+-2 for u in range(6) for v in range(2*u) "
            "for w in range(v+2) for x in range(3*v+w))",
            {},
            _shifts(),
        ),
    )
