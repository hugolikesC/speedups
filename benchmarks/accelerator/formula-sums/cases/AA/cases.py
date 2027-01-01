"""Six point ledgers with a quadratic rule at each zero-based step x.

Positive entries credit points and negative entries debit them. All
comparisons and scores use integers, including at the two crossings.
"""


def _strict(n):
    # Subtracting the right side gives (x-1)(x-(n-1)). The credits
    # are cubes from 3 through n-1. Steps 0, 1 and n-1 debit n in all.
    source = "sum((x + 1)**3 if x**2 + n < n * x + 1 else -x for x in range(n))"
    want = ((n-1)*n // 2)**2 - 1 - 8 - n
    return "Strict interior between distant roots", source, dict(n=n), want


def _outside(n, centre):
    # Both roots centre-1 and centre+1 pay. Only the odd award at
    # centre is missing from the first n odd numbers, whose sum is n².
    source = "sum(2 * x + 1 for x in range(n) if 1 - (x - centre)**2 <= 0)"
    want = n*n - (2*centre + 1)
    return "One gap between inclusive roots", source, dict(n=n, centre=centre), want


def _fractional(n, scale):
    # The lower root is 5-1/scale. The strict test admits 5 but skips
    # 11. Replace six squares by six linear entries, using sum(5..10)=45.
    source = ("sum(3 - 2 * x if 0 > (scale * (x - 5) + 1) * (x - 11) "
              "else x**2 for x in range(n))")
    all_squares = (n-1)*n*(2*n-1) // 6
    replaced = (10*11*21 - 4*5*9) // 6
    want = all_squares - replaced + 6*3 - 2*45
    return "Fraction just below five", source, dict(n=n, scale=scale), want


def _irrational(n):
    # The concave score is 200 at 4 and 25, and 240 at 5 and 24.
    # Thus 5..24 receive odd squares. The first k odd squares sum to
    # k(4k²-1)/3. The debits cover 1..5 and 26..n.
    source = ("sum((2 * x - 1)**2 if 2 * x * (29 - x) >= 201 "
              "else -(x + 1) for x in range(n))")
    credit = (24*(4*24*24-1) - 4*(4*4*4-1)) // 3
    debit = 15 + n*(n+1)//2 - 25*26//2
    return "Two irrational crossings", source, dict(n=n), credit - debit


def _adjacent(edge):
    # The difference factors as (x-edge)(x-edge-1). Both zeros lie
    # in the ledger, exactly at its last two steps. Each replaces a unit.
    n = edge + 2
    source = ("sum((x + 1)**3 if x * (x - 1) == edge * (2 * x - edge - 1) "
              "else 1 for x in range(n))")
    want = n-2 + (edge+1)**3 + (edge+2)**3
    return "Adjacent final ties", source, dict(n=n, edge=edge), want


def _negative(n):
    # The root at -2 is outside the ledger. Only the final step n-1
    # incurs a cubic debit after the first n-1 odd awards.
    source = ("sum(2 * x + 1 if (n - 1 - x) * (x + 2) != 0 "
              "else -(x**3) for x in range(n))")
    return "One negative root", source, dict(n=n), (n-1)**2 - (n-1)**3


def cases():
    return (_strict(10**15), _outside(10**12 + 19, 31622776),
            _fractional(23, 18 * 10**12), _irrational(37),
            _adjacent(31622776), _negative(10**14 + 9))
