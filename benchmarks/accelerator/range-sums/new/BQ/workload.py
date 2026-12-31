"""Paper needed for the craft festival's collection of paired stand maps."""

from random import Random


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("stand count outside the supported range")
    draw = Random(seed).getrandbits
    both_packs = 2 * (8 + draw(4))
    fixed_mm = 80 + draw(5)
    gap_mm = 18 + draw(4)

    # A map covers both endpoints and every stand along the row between them.
    bounds = ((n,), (0, 1))
    gaps = ("-", ("var", 0), ("var", 1))
    copies = ("+", both_packs, ("-", gaps, 1))
    length = ("+", fixed_mm, ("*", gap_mm, gaps))
    return bounds, ("*", copies, length)


def direct(bounds, expr):
    _, copies, length = expr
    base_copies = copies[1] - 1
    fixed_mm, gap_mm = length[1], length[2][1]
    total = 0
    for right in range(bounds[0][0]):
        for left in range(right):
            gaps = right - left
            total += (base_copies + gaps) * (fixed_mm + gap_mm * gaps)
    return total
