"""Budget pickups of reusable moving boxes at a growing rental depot.

Each pickup returns a few more boxes than the previous one. Partly filled
cages take a whole cage space on the truck. The carrier quotes a dispatch
fee plus a price per cage, subject to a minimum pickup charge. Inspection
is billed separately per box at a lower rate after a trial period. Some
depots also pay for each cage staged beyond the loading bay's capacity.
All amounts are in cents.
"""

from random import Random


def generate(seed, n):
    """Return the collection schedule and charges for n pickups."""
    rng = Random(seed)
    first = rng.randint(3, 11)
    growth = rng.randint(1, 5)
    capacity = rng.randint(16, 28)
    boxes = ("+", first, ("*", growth, "x"))

    dispatch = 100 * rng.randint(12, 20)
    cage_fee = 50 * rng.randint(14, 28)
    covered = rng.randint(2, 4)
    minimum = dispatch + covered * cage_fee
    quote = ("+", dispatch, ("*", cage_fee, "y"))
    haul = ("if", "y", "<=", 0, cage_fee, dispatch - minimum, minimum, quote)

    trial = rng.randint(6, 18)
    standard = rng.randint(20, 35)
    contract = standard - rng.randint(3, 9)
    rate = ("if", "x", "<", 0, 1, -trial, standard, contract)
    inspection = ("*", boxes, rate)

    staging = 0
    if rng.randrange(2):
        bay = covered + rng.randint(2, 4)
        premium = 25 * rng.randint(4, 12)
        overflow = ("*", premium, ("-", "y", bay))
        staging = ("if", "y", ">", 0, 1, -bay, overflow, 0)

    # The shifted numerator counts every started cage.
    expr = ("+", haul, ("+", inspection, staging))
    return n, growth, first + capacity - 1, capacity, expr


def direct(n, a, b, d, expr):
    """Invoice each collection from its actual box and cage counts."""
    _, haul, extras = expr
    minimum = haul[6]
    _, dispatch, per_cage = haul[7]
    cage_fee = per_cage[1]
    _, inspection, staging = extras
    rate = inspection[2]
    trial, standard, contract = -rate[5], rate[6], rate[7]
    if staging:
        bay, premium = -staging[5], staging[6][1]

    boxes = b - d + 1
    total = 0
    for pickup in range(n):
        cages, loose = divmod(boxes, d)
        if loose:
            cages += 1
        total += max(minimum, dispatch + cage_fee * cages)
        total += boxes * (standard if pickup < trial else contract)
        if staging and cages > bay:
            total += premium * (cages - bay)
        boxes += a
    return total
