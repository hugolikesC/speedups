"""Total sample cost for a catalogue of right triangular tile layouts.

The two perpendicular legs measure x+1 and y+1 tile pitches. A common
trim allowance covers both legs. To keep the silhouette close to an
isosceles triangle, the designer also limits the difference in length.

Face material costs a fixed number of credits per half-square tile of
net area, including cut pieces. That area is the product of the legs
in half-square units. Only the two legs get trim, priced per pitch.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # Reserve at least enough trim for a one-by-one sample. Even on
    # the largest canvas, 45 percent of n+h fits the linear limit.
    trim = max(2, (n + h) * rng.randint(35, 45) // 100)
    gap = max(1, trim * rng.randint(25, 45) // 100)
    params = {
        "n": n,
        "h": h,
        "trim": trim,
        "gap": gap,
        "face": rng.randint(2, 15),
        "edge": rng.randint(3, 24),
    }
    source = (
        "sum(face*(x + 1)*(y + 1) + edge*(x + y + 2) "
        "for x in range(n) for y in range(h) "
        "if x + y + 2 <= trim and x - y <= gap and y - x <= gap)"
    )
    return source, params


def direct(params):
    n, h = params["n"], params["h"]
    trim, gap = params["trim"], params["gap"]
    face, edge = params["face"], params["edge"]
    total = 0
    for x in range(n):
        # x-y <= gap gives the first possible row. If even this row
        # is too high or too costly in trim, later columns fail too.
        first = max(0, x - gap)
        if first >= h or x + first + 2 > trim:
            break
        width = x + 1
        perrow = face * width
        last = x + gap
        for y in range(first, h):
            height = y + 1
            length = width + height
            if length > trim or y > last:
                break
            total += perrow * height + edge * length
    return total
