"""Estimate a widening theater's support rail installation bill in cents.

Each higher row is wider by one seat. A cut rail counts as a whole
section because offcuts cannot be used on another row. Raising the lift
costs extra per row, and fitting each section costs more at height.
Long runs extrapolate the same synthetic seating plan.
"""

import random


def generate(seed, n):
    rng = random.Random(seed)
    seat_mm = rng.choice((475, 500, 525, 550))
    first_width_mm = rng.randint(12, 24) * seat_mm
    section_mm = rng.choice((1800, 2100, 2400, 3000))

    # Adding one less than a section makes floor division round width up.
    a = seat_mm
    b = first_width_mm + section_mm - 1
    d = section_mm

    # Each tier rises three or four units of 50 mm. The two height
    # premiums are quoted in cents per unit above the front row.
    rise = rng.choice((3, 4))
    setup = rng.randint(2200, 3800)
    lift = rng.randint(12, 25) * rise
    fitting = rng.randint(1500, 2600)
    reach = rng.randint(3, 9) * rise
    c = (setup, lift, fitting, 0, reach, 0, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    width = b - d + 1
    setup, lift, fitting, reach = c[0], c[1], c[2], c[4]
    total = 0
    for row in range(n):
        sections, remaining_mm = divmod(width, d)
        if remaining_mm:
            sections += 1
        total += setup + row * lift + sections * (fitting + row * reach)
        width += a
    return total
