"""Net component cost of wholesale stationery kits, in cents."""

SOURCE = "sum((order[2] - order[3]) * (component[2] * item[1] + component[3]) * (item[2] - item[3]) for order in orders for component in contents if order[1] == component[0] for item in catalogue if item[0] == component[1])"


def direct(data):
    orders = data["orders"]
    contents = data["contents"]
    catalogue = data["catalogue"]
    return sum(
        (order[2] - order[3])
        * (component[2] * item[1] + component[3])
        * (item[2] - item[3])
        for order in orders
        for component in contents if order[1] == component[0]
        for item in catalogue if item[0] == component[1]
    )


# Packet sizes and base unit costs for pencils, pens, pads, erasers,
# folders, highlighters, envelopes and glue sticks.
_PRODUCTS = ((12, 9), (10, 23), (5, 135), (20, 16), (10, 47), (6, 76), (25, 6), (8, 94))


def generate(seed, n):
    """Create a batch of order lines, kit contents and wholesale prices."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 orders")

    # A local integer recurrence makes the same draws on every interpreter.
    state = seed & 0x7FFFFFFF

    def draw(limit):
        nonlocal state
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        return (state * limit) >> 31

    kits = max(1, n // 8)
    catalogue = []
    first = draw(len(_PRODUCTS))
    for serial in range(min(n, kits + 5)):
        size, base = _PRODUCTS[(first + serial) % len(_PRODUCTS)]
        price = base + draw(1 + base // 4)
        rebate = draw(1 + price // 5) if draw(3) else 0
        catalogue.append((20_000 + serial, size, price, rebate))

    # Adjacent kits share some supplies. A kit never lists an item twice.
    contents = []
    for kit in range(kits):
        width = min(len(catalogue), 2 + draw(5))
        for offset in range(width):
            sku, size, _, _ = catalogue[kit + offset]
            units = (1, 2, 3, size, size + 1, 2 * size)[draw(6)]
            packets, loose = divmod(units, size)
            contents.append((10_000 + kit, sku, packets, loose))

    orders = []
    for _ in range(n):
        customer = 30_000 + draw(1 + n // 4)
        # A few standard kits are requested more often than specialist ones.
        kit_code = 10_000 + min(draw(kits), draw(kits))
        shipped = (1, 2, 4, 5, 6, 10, 12, 20, 24, 48)[draw(10)]
        event = draw(12)
        if event == 0:
            shipped, returned = 0, shipped
        elif event == 1:
            returned = shipped
        elif event < 5:
            returned = draw(shipped)
        else:
            returned = 0
        orders.append((customer, kit_code, shipped, returned))

    return {"orders": tuple(orders), "contents": tuple(contents), "catalogue": tuple(catalogue)}
