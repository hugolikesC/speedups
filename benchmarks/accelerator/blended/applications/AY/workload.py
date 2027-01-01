"""Quote a run of hanging display rails in a tapered shop, in cents.

Each bay is a little wider than the last. Divide its rail into the fewest
spans that meet the shop's spacing rule. Adjacent spans share a suspension
cable, so y spans need y+1 cables. A rising ceiling adds a fixed charge
per cable per bay. Cables visible through the window get decorative caps.

Long rails have a brace at every interior joint. Some shops also hire a
second installer for the longest rails and pay by the span.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    """Return the quote for n bays with lengths and span limits in centimetres."""
    rng = Random(seed)
    start = rng.randrange(60, 81, 5)
    growth = rng.randint(1, 3)
    limit = rng.choice((40, 45, 50))
    length = ("+", start, ("*", growth, "x"))
    rail = ("*", rng.randint(2, 7), length)

    # The window includes the bays at both edges of its sight line.
    centre = rng.randint(6, 17)
    radius = rng.randint(1, 4)
    plain = rng.randint(75, 150)
    capped = plain + rng.randint(80, 160)
    fitting = ("if", "x", "<=", 1, -2*centre, centre**2 - radius**2, capped, plain)
    cable = ("+", fitting, ("*", rng.randint(1, 3), "x"))
    suspension = ("*", ("+", "y", 1), cable)

    joints = ("if", "y", ">=", 0, 1, -rng.randint(3, 4),
              ("*", rng.randint(35, 85), ("-", "y", 1)), 0)
    extras = joints
    if rng.randrange(2):
        helper = ("if", "y", ">", 0, 1, -rng.randint(5, 6),
                  ("*", rng.randint(50, 150), "y"), 0)
        extras = ("+", joints, helper)

    # Rounding up counts a partial span, with no extra span at exact fits.
    return n, growth, start + limit - 1, limit, ("+", ("+", rail, suspension), extras)


def direct(n, a, b, d, expr):
    """Price each bay using the generated shop's rates and window boundaries."""
    rail, suspension = expr[1][1:]
    per_cm = rail[1]
    fitting, rise = suspension[2][1:]
    centre = -fitting[4] // 2
    radius = isqrt(centre**2 - fitting[5])
    left, right = centre - radius, centre + radius
    capped, plain = fitting[6:]
    extra_cable = rise[1]

    extras = expr[2]
    if extras[0] == "+":
        joints, helper = extras[1:]
        solo_limit, helper_rate = -helper[5], helper[6][1]
    else:
        joints = extras
        solo_limit = helper_rate = 0
    brace_from, brace_rate = -joints[5], joints[6][1]

    length = b - d + 1
    total = 0
    for x in range(n):
        spans, remainder = divmod(length, d)
        if remainder:
            spans += 1
        fitting_rate = capped if left <= x <= right else plain
        total += per_cm * length + (spans + 1) * (fitting_rate + extra_cable*x)
        if spans >= brace_from:
            total += (spans - 1) * brace_rate
        if helper_rate and spans > solo_limit:
            total += spans * helper_rate
        length += a
    return total
