"""Count ways to split two ordered batches of print samples for review.

Take the first x+1 red cards and the first y+1 blue cards for this session.
The tails stay in storage. Pick one card of each colour as a reference.
That leaves x red and y blue cards for the comparison rack. Pair them in
stack order until one colour runs out. Each unmatched card needs a single
holder for its colour. The rack load and both holder limits count cards.

A plan also names one rack card for a second scan, or skips the second
scan. The two reference choices and this option give (x+1)(y+1)(x+y+1)
plans per feasible split. The references have separate stands.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    red, blue = max(0, n - 1), max(0, h - 1)
    # Choose a minimum review size and rack capacity from the available
    # cards. Capacity never exceeds half the combined supply.
    params = {
        "n": n,
        "h": h,
        "minimum": (red + blue) * rng.randint(16, 22) // 100,
        "capacity": (red + blue) * rng.randint(43, 50) // 100,
        "redsolo": red * rng.randint(32, 40) // 100,
        "bluesolo": blue * rng.randint(32, 40) // 100,
    }
    source = (
        "sum((x + 1) * (y + 1) * (x + y + 1) for x in range(n) for y in range(h) "
        "if x + y >= minimum and x + y <= capacity "
        "and x - y <= redsolo and y - x <= bluesolo)"
    )
    return source, params


def direct(params):
    n, h = params["n"], params["h"]
    minimum, capacity = params["minimum"], params["capacity"]
    low, high = -params["bluesolo"], params["redsolo"]
    if h == 0:
        return 0
    total = 0
    for x in range(n):
        redchoices = x + 1
        for y in range(h):
            load = x + y
            if minimum <= load <= capacity and low <= x - y <= high:
                total += redchoices * (y + 1) * (load + 1)
    return total
