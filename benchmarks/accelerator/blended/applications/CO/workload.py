"""Budget paper, ink and overtime premiums for a series of print runs.

Each run is a larger order of single-sided flyers in a different spot
colour. The shop must buy whole cartridges for each colour separately.
A carton discount applies to all cartridges in a qualifying order. Some
suppliers offer a further discount at two cartons. Each run has one
regular shift, with a premium per sheet printed beyond that shift.
All costs are in cents. Regular wages are already in the shop budget.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.choice((200, 300, 400, 500))
    increment = rng.choice((75, 100, 125, 150, 200, 250))
    capacity = rng.choice((500, 650, 800, 900, 1000))
    paper_price = rng.randint(2, 5)
    retail = rng.randint(2700, 5600)
    carton = rng.choice((4, 6, 8))
    discount = rng.randint(75, 150)
    regular = rng.choice((1500, 2000, 2250, 3000, 3600))
    premium = rng.randint(1, 3)

    sheets = ("+", first, ("*", increment, "x"))
    paper = ("*", paper_price, sheets)

    # The order qualifies at exactly one carton, even for a partial last fill.
    bulk = retail - discount
    if rng.randrange(2):
        bulk = ("if", "y", ">=", 0, 1, -2 * carton, retail - 2 * discount, bulk)
    price = ("if", "y", ">=", 0, 1, -carton, bulk, retail)
    ink = ("*", "y", price)

    # A run ending at the shift limit incurs no premium.
    excess = ("-", sheets, regular)
    overtime = ("if", "x", ">", 0, increment, first - regular,
                ("*", premium, excess), 0)
    total = ("+", ("+", paper, ink), overtime)
    # The adjusted intercept rounds the ink requirement up to whole cartridges.
    return n, increment, first + capacity - 1, capacity, total


def direct(n, a, b, d, expr):
    _, (_, paper, ink), overtime = expr
    per_sheet = paper[1]
    _, _, _, _, _, cutoff, bulk, retail = ink[2]
    carton = -cutoff
    if type(bulk) is tuple:
        second_tier, lowest, bulk_price = -bulk[5], bulk[6], bulk[7]
    else:
        second_tier = carton
        lowest = bulk_price = bulk
    _, premium, (_, _, regular) = overtime[6]

    total = 0
    sheets = b - d + 1
    for _ in range(n):
        cartridges, leftover = divmod(sheets, d)
        if leftover:
            cartridges += 1
        if cartridges < carton:
            price = retail
        elif cartridges < second_tier:
            price = bulk_price
        else:
            price = lowest
        total += sheets * per_sheet + cartridges * price
        if sheets > regular:
            total += (sheets - regular) * premium
        sheets += a
    return total
