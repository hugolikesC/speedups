"""Integer grid sums with exact and nearly exact half steps."""


def _scaled(k):
    """Keep the parity patterns intact for any positive scale k."""
    d = 2*k + 2

    # Take points below y = d - x/2 by a positive distance of at most
    # half a unit. The upper inequality misses the edge by 1/(2d).
    # Thus x + 2y = 2d - 1, one odd x per row. The cost (x + 2y)^3
    # is constant at all d points, even at the two corners of the strip.
    below = (
        "Just below a falling edge", 2*d, d,
        ((d, 2*d, 2*d*d - 1), (-d, -2*d, -d*(2*d - 1))),
        (0, 0, 0, 0, 0, 0, 1, 6, 12, 8),
        d*(2*d - 1)**3,
    )

    # Take the nearest integer y to z = x/2 + (x - pivot)/(2d).
    # Enforce z - 1/2 <= y < z + 1/2 so the exact tie rounds down.
    # The perturbation has magnitude below 1/2. Even x contribute zero
    # to x^2(2y - x). Odd x through pivot contribute -x^2 and later
    # odd x contribute +x^2. With S(n) = n(4n^2 - 1)/3 the sum of
    # the first n odd squares, S(2k) - 2S(k) = 8k^3.
    pivot = 2*k - 1
    rounding = (
        "A moving half step with one tie", 4*k, 2*k + 1,
        ((d + 1, -2*d, d + pivot), (-d - 1, 2*d, d - 1 - pivot)),
        (0, 0, 0, 0, 0, 0, -1, 2, 0, 0),
        8*k**3,
    )

    # Strict edges x/2 < y < 2m - x/2 give columns 2i and 2i+1 the
    # same rows i+1 through 2m-i-1 for 0 <= i < m. Both final columns
    # are empty. The rows average m, so y(2x+1)^2 totals
    # m(2m-2i-1)(32i^2 + 32i + 10) per pair. Summing powers of i
    # through degree three gives 2m^3(8m^2+7)/3.
    m = d - 1
    wedge = (
        "Paired columns between two strict edges", 2*d, 2*m + 1,
        ((d, -2*d, -1), (d - 1, 2*(d - 1), 4*m*(d - 1) - 1)),
        (0, 0, 1, 0, 4, 0, 0, 4, 0, 0),
        2*m**3*(8*m*m + 7)//3,
    )

    # Set s = 2(y - j + 1) - x. The first rule requires d*s >= 1.
    # The others bound d(s-1) by both p(left+1-x) and q(x-left).
    # These lines intersect at left + p/(p+q), just below a half step.
    # Integer s >= 1 forces left <= x <= left+1. At either endpoint
    # one bound is zero, hence s = 1. Parity leaves only x = 2j+1,
    # y = 2j. The four large terms of (x-y)^3 sum to one there.
    j = d - 2
    left = 2*j
    base = 2*d*(j - 1)
    p, q = d - 1, d
    peak = (
        "One surviving point beside a narrow peak", 2*d, 2*d,
        ((d, -2*d, -base - 1),
         (p - d, 2*d, base + d + p*(left + 1)),
         (-q - d, 2*d, base + d - q*left)),
        (0, 0, 0, 0, 0, 0, 1, -3, 3, -1),
        1,
    )
    return below, rounding, wedge, peak


def cases():
    """Choose 2d = 10^15 to reach the coefficient and dimension limits."""
    return _scaled(249_999_999_999_999)
