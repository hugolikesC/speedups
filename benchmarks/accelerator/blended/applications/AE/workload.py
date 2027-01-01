"""Quote packing and local delivery for a growing weekly order of ceramic bowls.

Each bowl needs a sleeve. Dividers fix the carton capacity, and a partly
filled carton costs as much to ship as a full one. The carrier revises the
carton rate at renewal. Each volume discount applies to cartons above its
threshold in a single dispatch and stacks with earlier discounts.

The result is the total in cents. Week zero is the first dispatch.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.choice((6, 8, 12))
    initial = rng.randint(1, 2 * capacity)
    growth = rng.randint(1, 4)
    sleeve = rng.randint(8, 16)
    renewal = rng.choice((4, 8, 13, 26))
    original = rng.randint(225, 425)
    revised = original + rng.randint(15, 60)

    quantity = ("+", initial, ("*", growth, "x"))
    rate = ("if", "x", "<", 0, 1, -renewal, original, revised)
    bill = ("+", ("*", sleeve, quantity), ("*", "y", rate))
    threshold = 0
    for _ in range(rng.randint(1, 3)):
        threshold += rng.randint(4, 8)
        saving = rng.randint(5, 25)
        discount = ("*", saving, ("-", "y", threshold))
        bill = ("-", bill, ("if", "y", ">", 0, 1, -threshold, discount, 0))

    # Offset the numerator to include a final partially filled carton.
    return n, growth, initial + capacity - 1, capacity, bill


def direct(n, a, b, d, expr):
    # Recover the quoted terms once, starting with the largest threshold.
    discounts = []
    while expr[0] == "-":
        _, expr, band = expr
        discounts.append((-band[5], band[6][1]))
    sleeve = expr[1][1]
    rate = expr[2][2]
    renewal, original, revised = -rate[5], rate[6], rate[7]

    bowls = b - d + 1
    total = 0
    for week in range(n):
        cartons, loose = divmod(bowls, d)
        if loose:
            cartons += 1
        price = original if week < renewal else revised
        charge = sleeve * bowls + price * cartons
        for threshold, saving in discounts:
            if cartons > threshold:
                charge -= saving * (cartons - threshold)
        total += charge
        bowls += a
    return total
