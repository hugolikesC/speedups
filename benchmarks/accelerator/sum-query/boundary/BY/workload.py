"""Total quoted margins across compatible teacup gift sets."""

SOURCE = "sum(order[1] * (order[2] - cup[2] - saucer[2] - carton[1]) - carton[2] for order in orders for cup in cups if cup[1] == order[0] for saucer in saucers if saucer[0] == cup[0] for carton in cartons if carton[0] >= saucer[1])"


def direct(data):
    orders = data["orders"]
    cups = data["cups"]
    saucers = data["saucers"]
    cartons = data["cartons"]
    return sum(order[1] * (order[2] - cup[2] - saucer[2] - carton[1]) - carton[2]
               for order in orders
               for cup in cups if cup[1] == order[0]
               for saucer in saucers if saucer[0] == cup[0]
               for carton in cartons if carton[0] >= saucer[1])


def generate(seed, n):
    """Sample n quote lines per table, retaining each line's identity."""
    if not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 rows per table")
    state = seed & 0xFFFFFFFF

    def draw(count):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state * count) >> 32

    glazes = (0, 0, 1, 1, 2, 3, 4, 5)
    feet = (0, 0, 1, 1, 1, 2, 3)
    widths = (136, 140, 144, 144, 148, 152, 160)
    quantities = (12, 24, 36, 48, 72, 96, 144)
    orders, cups, saucers, cartons = [], [], [], []
    for i in range(n):
        # Each six-line assortment starts with the shop's white house set.
        if i % 6 == 0:
            wanted = glaze = 0
            foot = recess = 1
            diameter = capacity = 144
        else:
            wanted = glazes[draw(len(glazes))]
            glaze = glazes[draw(len(glazes))]
            foot = feet[draw(len(feet))]
            recess = feet[draw(len(feet))]
            diameter = widths[draw(len(widths))]
            capacity = widths[draw(len(widths))]
        line = i + 1
        orders.append((wanted, quantities[draw(len(quantities))], 660 + draw(541), line))
        cups.append((foot, glaze, 280 + draw(371), line))
        saucers.append((recess, diameter, 90 + draw(151), line))
        cartons.append((capacity, 40 + draw(96), 400 + draw(1501), line))
    return {"orders": tuple(orders), "cups": tuple(cups),
            "saucers": tuple(saucers), "cartons": tuple(cartons)}
