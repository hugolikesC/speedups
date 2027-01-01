"""How much position error accumulates when equally spaced labels snap to whole pixels using ties to even?"""


def solve(seed, n):
    error = 0
    ups = 0
    ties = 0
    for i in range(n):
        location = seed + 37 * i
        pixel = location // 16
        fraction = location % 16
        if fraction == 8:
            ties += 1
        if fraction > 8 or fraction == 8 and pixel % 2 == 1:
            pixel += 1
            ups += 1
        error += 16 * pixel - location
    return error, ups, ties


def control(seed, n):
    # The odd spacing visits all 32 residues once per cycle. Errors cancel.
    cycles, tail = divmod(n, 32)
    error = 0
    ups = 15 * cycles
    ties = 2 * cycles
    for x in range(seed, seed + 37 * tail, 37):
        lower, fraction = divmod(x, 16)
        nearest = (x + 7 + lower % 2) // 16
        ups += nearest - lower
        ties += fraction == 8
        error += 16 * nearest - x
    return error, ups, ties
