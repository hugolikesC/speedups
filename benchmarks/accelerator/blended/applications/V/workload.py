"""Quote cutting, packing and offcut losses for upholstery rolls in cents.

Each roll supplies one fabric shade. A full-width seat blank consumes a
fixed length in centimetres. The last short piece cannot join another roll,
so the shop charges its fabric cost as waste. Crews process shorter rolls
first, with a fixed length increase per roll. Later rolls incur overtime.
Bundle size determines whether blanks fit a bag, an optional carton or
need individual wrapping on a pallet. Long series extrapolate this schedule.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    blank = rng.choice((58, 63, 68, 72, 75, 82, 90))
    gain = rng.randint(12, 30)
    first = rng.randint(5 * blank, 11 * blank - 1)
    regular = rng.randint(30, 75)
    shift = rng.randint(8, 28)
    overtime = regular + rng.randint(15, 30)
    rate = ("if", "x", "<", 0, 1, -shift, regular, overtime)

    bag_limit = rng.randint(12, 17)
    bag = rng.randint(150, 250)
    pallet = rng.randint(450, 620)
    wrap = rng.randint(8, 14)
    bulky = ("+", pallet, ("*", wrap, "y"))
    if rng.randrange(2):
        carton_limit = bag_limit + rng.randint(8, 14)
        carton = rng.randint(310, 430)
        bulky = ("if", "y", "<=", 0, 1, -carton_limit, carton, bulky)
    packing = ("if", "y", "<=", 0, 1, -bag_limit, bag, bulky)

    # y is the number of whole blanks. Charge only the leftover centimetres.
    length = ("+", first, ("*", gain, "x"))
    offcut = ("-", length, ("*", blank, "y"))
    waste = ("*", rng.randint(7, 23), offcut)
    quote = ("+", ("*", rate, "y"), ("+", packing, waste))
    return n, gain, first, blank, quote


def direct(n, a, b, d, expr):
    """Price each roll by cutting whole blanks and measuring the remainder."""
    _, (_, rate, _), (_, packing, waste) = expr
    shift, regular, overtime = -rate[5], rate[6], rate[7]
    bag_limit, bag, bulky = -packing[5], packing[6], packing[7]
    if bulky[0] == "if":
        carton_limit, carton, bulky = -bulky[5], bulky[6], bulky[7]
    else:
        carton_limit, carton = bag_limit, bag
    _, pallet, (_, wrap, _) = bulky
    per_cm = waste[1]

    total = 0
    length = b
    for roll in range(n):
        pieces, remainder = divmod(length, d)
        total += pieces * (regular if roll < shift else overtime)
        total += remainder * per_cm
        if pieces <= bag_limit:
            total += bag
        elif pieces <= carton_limit:
            total += carton
        else:
            total += pallet + wrap * pieces
        length += a
    return total
