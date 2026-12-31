"""Invoice a retailer for runs of shelf cards under an output discount contract."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    shops = rng.randint(3, 15)
    lines = rng.randint(8, 30)
    list_price = rng.randint(20, 49)
    discount = rng.randint(2, 5)
    bulk_discount = discount + rng.randint(2, 6)
    artwork = rng.randint(200, 900)

    # Each order adds one shop and one product line. The quote uses
    # the largest planned run to set two whole-card breakpoints.
    last = max(0, n - 1)
    peak = (shops + last) * (lines + last)
    medium = max(100, (peak + 3) // 4)
    bulk = max(300, (3 * peak + 3) // 4)

    quantity = ("*", ("+", shops, "x"), ("+", lines, "x"))
    slope, initial = shops + lines, shops * lines
    standard_cut = ("if", ">=", 1, slope, initial - medium, -discount, 0)
    cut = ("if", ">=", 1, slope, initial - bulk, -bulk_discount, standard_cut)
    charge = ("*", quantity, ("+", list_price, cut))
    setup = ("if", "==", 0, 1, 0, artwork, 0)
    return n, ("+", charge, setup)


def direct(n, expr):
    """Apply the highest qualifying discount to every card in each run."""
    _, (_, quantity, prices), setup = expr
    shops, lines = quantity[1][1], quantity[2][1]
    _, full_price, bulk_rule = prices
    medium_rule = bulk_rule[6]
    initial = shops * lines
    bulk = initial - bulk_rule[4]
    medium = initial - medium_rule[4]
    bulk_price = full_price + bulk_rule[5]
    medium_price = full_price + medium_rule[5]

    total = setup[5] if n else 0
    for order in range(n):
        output = (shops + order) * (lines + order)
        if output >= bulk:
            price = bulk_price
        elif output >= medium:
            price = medium_price
        else:
            price = full_price
        total += output * price
    return total
