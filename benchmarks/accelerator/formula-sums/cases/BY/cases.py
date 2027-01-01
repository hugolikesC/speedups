"""Six raster sums on strips less than one row high.

Coordinates count grid steps. Charges use counts, products of row and
column numbers, or signed offsets in grid units raised to a power.
"""


def _falling_cubes(start, count):
    # Sum (start-7*j)^3. Center j on (count-1)/2. Odd centered
    # moments vanish and its variance is (count²-1)/12.
    twice_mean = 2*start-7*(count-1)
    return count*twice_mean*(twice_mean**2+49*(count**2-1))//8


def cases():
    # The only integer strictly between the two levels would give
    # 4*y-6*x = 1, impossible since both terms are even.
    empty = (
        "Open strip between even levels",
        "sum(1 for x in range(n) for y in range(h) if 6*x < 4*y and 4*y < 6*x+2)",
        {"n": 67, "h": 100},
        0,
    )

    # For each group j, the hits (3j,2j) and (3j+1,2j+1) have
    # x-y = j. Together they cost 4*i³-i² for i=j+1. Only the
    # first pixel of group m fits in the last column.
    m = 300000000000001
    tri = m*(m+1)//2
    pairs = (
        "Two hits per three columns",
        "sum((x-y+1)**2*(y+1) for x in range(n) for y in range(h) if 2*x <= 3*y and 3*y < 2*x+2)",
        {"n": 3*m+1, "h": 2*m+1},
        4*tri**2-m*(m+1)*(2*m+1)//6+(m+1)**2*(2*m+1),
    )

    # Levels edge and edge+1 give (5j+2,2m-2j) and (5j,2m+1-2j).
    # The crop removes the last pixel of the first level and the
    # first pixel of the second. Both signed offsets decrease by 7.
    m = 13
    falling = (
        "Falling strip cropped at both ends",
        "sum((y-x)**3 for x in range(n) for y in range(h) if -5*y <= 2*x-edge and edge+2 > 2*x+5*y and x > 1 and 0 < y)",
        {"n": 5*m+3, "h": 2*m+2, "edge": 10*m+4},
        _falling_cubes(2*m-2, m)+_falling_cubes(2*m-6, m),
    )

    # The ceiling of the strip lies (cut-x)/(den+1) rows above y=x.
    # Its last positive gap is exactly 10^-15. Strict comparison
    # excludes the point of contact. Each earlier hit costs 27*x³.
    cut = 999999999999969
    contact = (
        "Near-parallel edges meet",
        "sum((x+2*y)**3 for x in range(n) for y in range(h) if x <= y and (den+1)*y < den*x+cut)",
        {"n": 10**15, "h": 10**15, "den": 10**15-1, "cut": cut},
        27*(cut*(cut-1)//2)**2,
    )

    # Write x = pitch*j+r with 0 <= r < pitch. The affine expression
    # lies in [0,span) only for r < span and y = x-j. Height limits
    # the last group to twelve pixels. Each group costs (j+1)³ per hit.
    pitch, span, m = 1000003, 17, 900000001
    groups = (
        "Sparse band with a partial final group",
        "sum((1+x-y)**3 for x in range(n) for y in range(h) if pitch*(y-x)+x >= 0 and pitch*(y-x) < span-x)",
        {"n": (m+1)*pitch, "h": m*(pitch-1)+12, "pitch": pitch, "span": span},
        span*(m*(m+1)//2)**2 + 12*(m+1)**3,
    )

    # On the equality, the lattice step (3,-2) changes x-5*y by 13.
    # The band permits only three consecutive levels, including -27
    # at (13,8). This gives one weighted sample.
    crossing = (
        "A seam crosses a narrow strip",
        "sum((x-y+1)**2*(x+2*y) for x in range(n) for y in range(h) if 2*x+3*y == 50 and -29 < x-5*y and x <= 5*y-26)",
        {"n": 41, "h": 26},
        6**2*29,
    )
    return empty, pairs, falling, contact, groups, crossing
