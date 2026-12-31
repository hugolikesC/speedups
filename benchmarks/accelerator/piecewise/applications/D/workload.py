"""Invoice a growing series of label shipments, with cumulative volume discounts."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    start = rng.randint(20, 55)
    regular = rng.randint(1250, 1950)
    reduced = regular - rng.randint(50, 110)
    bulk = reduced - rng.randint(65, 120)
    handling = rng.randint(275, 560)

    planned = n * (2 * start + n - 1) // 2
    first = max(250, (planned + 4) // 5)
    second = max(1000, (3 * planned + 3) // 4)

    # Twice the cumulative cartons through shipment x, less twice the target.
    slope = 2 * start + 1
    upper = ("if", ">=", 1, slope, 2 * (start - second), bulk, reduced)
    price = ("if", ">=", 1, slope, 2 * (start - first), upper, regular)
    charge = ("*", ("+", start, "x"), price)
    fee = ("if", "<", 0, 1, start - 48, handling, 0)
    return n, ("+", charge, fee)


def direct(n, expr):
    """Total the invoice in cents using the generated shipment schedule."""
    _, charge, fee = expr
    _, (_, start, _), price = charge
    _, _, _, _, first_offset, upper, regular = price
    _, _, _, _, second_offset, bulk, reduced = upper
    _, _, _, _, fee_offset, handling, _ = fee
    first = start - first_offset // 2
    second = start - second_offset // 2
    minimum = start - fee_offset

    shipped = total = 0
    for cartons in range(start, start + n):
        shipped += cartons
        rate = bulk if shipped >= second else reduced if shipped >= first else regular
        total += cartons * rate
        if cartons < minimum:
            total += handling
    return total
