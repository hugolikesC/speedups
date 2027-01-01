"""Budget separate brick deliveries for a row of gardens, in cents.

Each path starts at its garden gate and has one more course than the
previous path. A course is 20 cm deep, so the path midpoint is one
decimetre from the gate per course. The crew stages full packs there.
Packs cannot be shared between gardens.

The supplier includes a fixed carry distance, then charges per pack per
extra decimetre. A separate booking fee depends on the number of packs.
Some suppliers have a third fee tier for orders needing a lift.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randint(5, 10)
    across = rng.randint(4, 8)
    pack = rng.choice((24, 30, 36, 40, 48))
    price = pack * rng.randint(44, 110)
    per_dm = rng.randint(1, 4)
    included_dm = rng.randint(24, 68)

    small_limit = rng.randint(5, 9)
    small = rng.randint(9, 21) * 100
    truck = rng.randint(24, 45) * 100
    if rng.randrange(2):
        truck_limit = rng.randint(12, 18)
        lift = rng.randint(54, 88) * 100
        truck = ("if", "y", "<=", 0, 1, -truck_limit, truck, lift)
    booking = ("if", "y", "<=", 0, 1, -small_limit, small, truck)

    last_free = included_dm - first
    extra = ("*", per_dm, ("-", "x", last_free))
    carry = ("if", "x", ">", 0, 1, -last_free, extra, 0)
    subtotal = ("*", "y", ("+", price, carry))
    # Round the required brick count up to whole packs before pricing.
    return n, across, first * across + pack - 1, pack, ("+", subtotal, booking)


def direct(n, a, b, d, expr):
    first = (b - d + 1) // a
    _, subtotal, booking = expr
    _, price, carry = subtotal[2]
    included_dm = first - carry[5]
    per_dm = carry[6][1]
    small_limit = -booking[5]
    small, larger = booking[6:]
    if isinstance(larger, tuple):
        truck_limit = -larger[5]
        truck, lift = larger[6:]
    else:
        truck_limit = None
        truck = larger

    total = 0
    for x in range(n):
        courses = first + x
        packs, leftover = divmod(courses * a, d)
        if leftover:
            packs += 1
        if packs <= small_limit:
            fee = small
        elif truck_limit is not None and packs > truck_limit:
            fee = lift
        else:
            fee = truck
        total += packs * price + fee
        if courses > included_dm:
            total += (courses - included_dm) * per_dm * packs
    return total
