"""Grid sums where moving down one row can move a bound across much of the grid."""


def _cubes(t):
    # Forward difference at t is t cubed, including for negative t.
    return (t * (t - 1) // 2) ** 2


def _build(h):
    # h is a positive multiple of five. In each construction d is the
    # distance top-y below the highest row, starting at zero.
    size = 8*h
    top = size-1

    # 0 <= 5*x - p*d <= 1. At d >= 6 the lower bound exceeds top.
    # Since p is 2 modulo 5, the remainder needed to reach a multiple
    # of 5 is either 0 or 1 only at d = 0, 2, 5. Score (x+2*y+7)^3.
    p = size-3
    strip = ((-5, -p, -p*top), (5, p, p*top+1))
    three = ("Three points in the top six rows", size, size, strip,
             (343, 147, 294, 21, 84, 84, 1, 6, 12, 8),
             (2*top+7)**3 + ((2*p+1)//5 + 2*(top-2)+7)**3
             + (p + 2*(top-5)+7)**3)

    # -h <= top-x-2*h*d < h. Starting on the left, d drops from
    # 4 to 0 in five strips, each 2*h wide except the two half strips.
    # Sum (x-y)^3 in each strip using the discrete primitive above.
    step = 2*h
    stairs = ((-1, step, step*top+h-size), (1, -step, h+top-step*top))
    edges = (0, h, 3*h, 5*h, 7*h, size)
    total = 0
    for i in range(5):
        y = top-4+i
        total += _cubes(edges[i+1]-y) - _cubes(edges[i]-y)
    five = ("Five descending offsets with clipped ends", size, size, stairs,
            (0, 0, 0, 0, 0, 0, 1, -3, 3, -1), total)

    # |x-4h| + 2h*|y-mid| <= 4h. In the complete diamond, reflection
    # through its center negates (2*x-y-3)^3. The only missing point
    # is (size, mid), with weight size^3. Both vertical tips remain.
    mid = top-2
    diamond = tuple((u, v, 4*h*(1+u) + v*mid)
                    for u in (-1, 1) for v in (-step, step))
    clipped = ("Five row diamond missing its right tip", size, size, diamond,
               (-27, 54, -27, -36, 36, -9, 8, -12, 6, -1), -size**3)

    # With b = h+p*d the bounds are b+1/3 <= x <= b+d/4.
    # Rows 2 and 3 have nonempty real intervals but no integer x.
    # At d >= 4 even b already exceeds the final column.
    top = size-18
    p = 2*h-1
    gap = ((-3, -3*p, -3*p*top-3*h-1), (4, 4*p+1, (4*p+1)*top+4*h))
    empty = ("First integer crossing beyond the right edge", size, top+1,
             gap, (1, 3, 1, 0, 0, 0, 0, 999983, 0, 0), 0)
    return three, five, clipped, empty


def cases():
    return _build(125_000_000_000_000)
