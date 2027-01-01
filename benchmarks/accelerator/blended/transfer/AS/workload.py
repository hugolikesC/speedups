"""Count blank side padding in the print rasters for a stack of maps.

Each crop starts with a strip of spare dots on each side of the artwork.
A fractional feed correction shifts the artwork to the right early in the
stack and to the left late in the stack. The crop can expand on either side
to keep every map dot. Count the blank pixels before trimming, across short
overview sheets, detail sheets and an optional final run of tall foldouts.

The schedule models a linear shift relative to the middle sheet. Very long
stacks extrapolate that rule without imposing a physical printer width.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    step = rng.choice((1, 2))
    d = rng.choice((5, 7, 9, 11, 13))
    a, b = -step, step * (n // 2)
    dpi = rng.choice((150, 200, 300))
    margin = rng.randint(3, 9)
    details_begin = n * rng.randint(12, 28) // 100
    later = 11 * dpi
    if rng.getrandbits(1):
        foldouts_begin = n - n * rng.randint(5, 20) // 100
        later = ("if", "x", ">=", 0, 1, -foldouts_begin, 14 * dpi, later)
    height = ("if", "x", "<", 0, 1, -details_begin, 8 * dpi, later)

    # A shift within the original margins redistributes the same blank dots.
    distance = ("if", "y", "<", 0, 1, 0, ("-", 0, "y"), "y")
    padding = ("if", "y", "<=", 1, 0, -(margin * margin),
               2 * margin, ("+", margin, distance))
    return n, a, b, d, ("*", height, padding)


def direct(n, a, b, d, expr):
    _, height, padding = expr
    details_begin = -height[5]
    overview, later = height[6:]
    if type(later) is int:
        foldouts_begin, foldout, detail = n, 0, later
    else:
        foldouts_begin = -later[5]
        foldout, detail = later[6:]
    margin = padding[6] // 2

    total = 0
    for x in range(n):
        if x < details_begin:
            rows = overview
        elif x < foldouts_begin:
            rows = detail
        else:
            rows = foldout
        shift = (a * x + b) // d
        left_blank = max(0, margin + shift)
        right_blank = max(0, margin - shift)
        total += rows * (left_blank + right_blank)
    return total
