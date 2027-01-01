"""Three pairs of equivalent clipping rules on rectangular tile grids.

Coordinates count tiles from zero. Each retained tile earns an integer
number of points. Each pair should yield the same total even when the
two tests describe different regions between lattice points.
"""

from math import comb


def _band(n, k, start):
    # Offsets y-2x are 1, 2 and 3, worth 14*(x+1) points together.
    # The top edge leaves offsets 1 and 2 at x=k and none beyond.
    h = 2*k + 3
    full = (k*(k+1) - start*(start+1)) // 2
    want = 14*full + 5*(k+1)
    plain = ("sum((x + 1) * (y - 2 * x)**2 for x in range(n) for y in range(h) "
             "if x >= start and 2 * x < y and y <= 2 * x + 3)")
    # Rearranging gives 2*(y-2x)>1 and 5*(y-2x)<=17. The y terms
    # cancel in the start test. The final bound repeats the grid cut.
    tilted = ("sum((x + 1) * (y*y - 4*x*y + 4*x*x) for x in range(n) for y in range(h) "
              "if 5*y - 9*x <= x + 17 and 7*x + 1 < 3*x + 2*y "
              "and x + y > y + start - 1 and 2*x < h - 1)")
    return (("Top edge cuts a three tile band", plain, dict(n=n, h=h, start=start), want),
            ("Fractional bounds on the same band", tilted, dict(n=n, h=h, start=start), want))


def _line(m):
    # On 3x+2y=18m+1, x must be odd. Write x=2j+1 and y=9m-1-3j.
    # The height imposes j>=m, the width j<2m. The score per point
    # is 12*j²*(3m-j). Subtract the two ordinary prefix power sums.
    n, h, level = 4*m + 1, 6*m, 18*m + 1
    squares = (2*m*(2*m-1)*(4*m-1) - m*(m-1)*(2*m-1)) // 6
    cubes = (m*(2*m-1))**2 - (m*(m-1)//2)**2
    want = 12 * (3*m*squares - cubes)
    exact = ("sum((x - 1)**2 * (y + 1) for x in range(n) for y in range(h) "
             "if 3*x + 2*y == level)")
    # The strict bounds require level-1 < 3x+2y < level+1.
    strip = ("sum((x*x - 2*x + 1) * (1 + y) for x in range(n) for y in range(h) "
             "if 2*x + y - level < 1 - x - y and level - 1 - x < 2*x + 2*y)")
    return (("Odd columns on a descending line", exact, dict(n=n, h=h, level=level), want),
            ("Two open edges force equality", strip, dict(n=n, h=h, level=level), want))


def _corner(margin):
    # With u=x-margin, v=y-1, the diagonals j=u+v run from 0 to
    # 2*margin-1. On each, (u+1)(v+1) sums to choose(j+3,3).
    # Multiplying by j+1 adds 4*choose(j+3,4) to that value.
    # Summing these two binomial coefficients gives the result below.
    n, h = 3*margin + 2, 2*margin + 1
    want = comb(h+2, 4) + 4*comb(h+2, 5)
    corner = ("sum((x - margin + 1) * y * (x + y - margin) "
              "for x in range(n) for y in range(h) "
              "if x >= margin and y > 0 and x + y < n - 1)")
    # Swap axes. With the new height, 2*h-3 is odd and the closed
    # bound gives x+y <= h-2. Both side tests cancel one coordinate.
    swapped = ("sum(x * (y + 1 - margin) * (x + y - margin) "
               "for x in range(n) for y in range(h) "
               "if y + x >= x + margin and y < x + y and 2*x + 2*y <= 2*h - 3)")
    return (("Inset triangular corner", corner, dict(n=n, h=h, margin=margin), want),
            ("Transposed corner with closed edge", swapped, dict(n=h, h=n, margin=margin), want))


def cases():
    return (_band(10**15, 10**14 + 27, 10**13 + 9)
            + _line(5 * 10**13) + _corner(13))
