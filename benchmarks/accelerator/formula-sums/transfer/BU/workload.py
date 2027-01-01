"""Estimate yarn in a tapered diagonal band of tufted diamonds.

A textile sampler reserves one square panel per chart position. Diamonds
grow by one stitch of radius per column, and pile height increases by a
tenth of a millimetre per row. Only panels inside the band get this yarn.
A loop goes up and down once and uses a fixed bridge behind the fabric.
The total is in tenths of a millimetre and excludes travel between panels.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    across, down = max(0, n-1), max(0, h-1)
    span = across+down
    # The first and last diagonals cut the ends. Two oblique lines
    # taper the band along the warp and weft directions.
    params = {
        "n": n,
        "h": h,
        "start": span*rng.randint(18, 21)//100,
        "stop": span*rng.randint(43, 49)//100+1,
        "warp": across*rng.randint(59, 69)//100,
        "weft": down*rng.randint(61, 70)//100,
        "core": rng.randint(1, 5),
        "pile": rng.randint(18, 35),
        "bridge": rng.randint(12, 23),
    }
    # Ring k contains 4*k loops around a single central loop, giving
    # 1 + 2*r*(r+1) loops for radius r.
    source = (
        "sum((1 + 2 * (core + x) * (core + x + 1)) * (bridge + 2 * (pile + y)) "
        "for x in range(n) for y in range(h) if start <= x + y and x + y < stop "
        "and 2 * x - y <= warp and 2 * y - x <= weft)"
    )
    return source, params


def direct(params):
    n, h = params["n"], params["h"]
    if not n or not h:
        return 0
    start, stop = params["start"], params["stop"]
    warp, weft = params["warp"], params["weft"]
    core, pile, bridge = params["core"], params["pile"], params["bridge"]
    total = 0
    for x in range(n):
        radius = core+x
        loops = 1+2*radius*(radius+1)
        twice = 2*x
        for y in range(h):
            diagonal = x+y
            if start <= diagonal < stop and twice-y <= warp and 2*y-x <= weft:
                total += loops*(bridge+2*(pile+y))
    return total
