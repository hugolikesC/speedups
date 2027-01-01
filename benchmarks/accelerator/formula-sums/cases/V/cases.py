"""Tiny triangular selections on large pixel grids.

Coordinates are integer pixel offsets. The results count filter work
or accumulate spatial moments, including signed ones. The expected
values use only fixed small stencils or sums of their moments.
"""


def cases():
    side = 10**15

    # At x+y=j each (x+1) by (y+1) tile needs j+2 taps per pixel.
    # The sum of tile areas on that diagonal is binomial(j+3, 3).
    taps = sum((j+1)*(j+2)*(j+3)//6 * (j+2) for j in range(7))
    origin = (
        "corner-taps",
        "sum((x + 1) * (y + 1) * (x + y + 2) "
        "for x in range(n) for y in range(h) if x + y < 7)",
        dict(n=side, h=side),
        taps,
    )

    # At the far corner 2*x-y equals z. Across the six selected pixels
    # the deviations from z are 0, -2, 1, -4, -1, 2. Their first three
    # power sums are -4, 26, -64. Expand the signed third moment.
    z = side // 2
    far = (
        "far-skew",
        "sum((2 * x - y)**3 for x in range(n) for y in range(h) "
        "if x >= cut - y)",
        dict(n=z+1, h=z+1, cut=2*z-2),
        6*z**3 - 12*z**2 + 78*z - 64,
    )

    # A weighted step budget admits rows of lengths 7, 5, 4, 2, 1.
    # Accumulate the difference between two mixed third moments.
    a, b = 123456789012345, 234567890123458
    moment = sum((a+i)**2*(b+j) - (a+i)*(b+j)**2
                 for j, length in enumerate((7, 5, 4, 2, 1))
                 for i in range(length))
    steps = (
        "weighted-steps",
        "sum(x * y * (x - y) for x in range(n) for y in range(h) "
        "if x >= left and bottom <= y and "
        "2 * (x - left) + 3 * (y - bottom) < 13)",
        dict(n=side, h=side-13, left=a, bottom=b),
        moment,
    )

    # Keep only the seam through a triangle with two open sides.
    # In local coordinates the four points are (1,1), (2,3), (3,5),
    # (4,7). The last is exactly on the closed diagonal boundary.
    a, b = 300000000000000, 250000000000000
    seam = (
        "seam-moment",
        "sum(x * y for x in range(n) for y in range(h) "
        "if -x < -left and y > bottom and y - bottom <= 11 - (x - left) "
        "and 2 * x == y + bias)",
        dict(n=side, h=side, left=a, bottom=b, bias=2*a-b+1),
        4*a*b + 10*b + 16*a + 50,
    )

    # The image boundary clips off the fourth row. Count a square
    # filter footprint per column of each prefix. The surviving rows
    # contribute 4*n-6, 4*(3*n-3) and 9*(2*n-1) taps.
    clipped = (
        "clipped-tip",
        "sum((x + 1) * (y + 1)**2 for x in range(n) for y in range(h) "
        "if y + edge < x)",
        dict(n=side, h=3, edge=side-5),
        34*side - 27,
    )

    # Put x=base+u, y=base+v. The large integer multipliers give
    # side*u <= (side-1)*v. At v=0 only u=0 fits. For 1<=v<=4 the
    # allowed u range from 0 to v-1. Count the pixels and add their
    # cubed offsets from the diagonal, even when large products cancel.
    sliver = (
        "near-diagonal",
        "sum(1 + (y - x)**3 for x in range(n) for y in range(h) "
        "if x >= base and y <= base + 4 and high * x <= low * y + base)",
        dict(n=side, h=side, base=912345678901234, high=side, low=side-1),
        11 + 4*1**3 + 3*2**3 + 2*3**3 + 4**3,
    )
    return origin, far, steps, seam, clipped, sliver
