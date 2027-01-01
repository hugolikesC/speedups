"""Strict comparisons with a phase offset of one numerator or sample tick.

The first three pairs differ by one unit before division. Subtracting
that unit changes a floor exactly when the higher numerator divides
evenly. The last pair follows the same line one sample apart.
"""


def _alternating(pairs):
    # At even x = 2j both floors are -j-1. At odd x = 2j+1 the left
    # falls to -j-2. The charges y³ and (x+y)³ therefore contribute
    # -(j+1)³ + (j-1)³ = -6j²-2 per pair.
    yes = (0, 0, 0, 0, 0, 0, 1, 3, 3, 1)
    no = (0, 0, 0, 0, 0, 0, 0, 0, 0, 1)
    answer = -pairs*(pairs-1)*(2*pairs-1) - 2*pairs
    return ("Alternating negative frames", 2*pairs, (-1, -2, 2), "<",
            (-1, -1, 2), yes, no, answer)


def _sparse(d, blocks):
    # The higher numerator is congruent to x+1 modulo d. The last
    # possible hit at x = blocks*d-1 is just outside the request.
    # At x = d*j-1 the extra x²y is (d*j-1)²*(1-d)*j.
    n = blocks*d - 1
    last = blocks - 1
    first = last*(last+1)//2
    second = last*(last+1)*(2*last+1)//6
    extra = (1-d)*(d*d*first**2 - 2*d*second + first)
    yes = (1, 1, 0, 0, 0, 0, 0, 1, 0, 0)
    no = (1, 1, 0, 0, 0, 0, 0, 0, 0, 0)
    return ("Last rare hit excluded", n, (1-d, 1-d, d), ">",
            (1-d, -d, d), yes, no, n*(n+1)//2 + extra)


def _delayed(step, d, n):
    # The right samples the preceding tick. Since 0 < step < d, a
    # strict drop visits each level from -2 through -1-floor(n*step/d)
    # once. The extra (-y-1)³ sums to the square of a triangular number.
    drops = n*step//d
    extra = (drops*(drops+1)//2)**2
    yes = (-1, 0, -3, 1, 0, -3, 0, 0, 0, -1)
    no = (0, 0, 0, 1, 0, 0, 0, 0, 0, 0)
    return ("One sample ahead", n, (-step, -step-1, d), "<",
            (-step, -1, d), yes, no, n*(n-1)*(2*n-1)//6 + extra)


def cases():
    # The short case hits x = 4, 15, 26, 37 including the last sample.
    # At hit j starting from zero, y = -2-5j and x+2y = j.
    # Replace four unit charges by 5 + j³.
    yes = (5, 0, 0, 0, 0, 0, 1, 6, 12, 8)
    no = (1, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    short = ("Four boundary ticks", 38, (-5, -2, 11), ">", (-5, -3, 11),
             yes, no, 38 + 4*4 + 0**3 + 1**3 + 2**3 + 3**3)
    return (short,
            _alternating(5 * 10**14),
            _sparse(10**9 + 27, 900000),
            # Consecutive Fibonacci numbers, ending on the last drop.
            _delayed(498454011879264, 806515533049393, 806515533049393))
