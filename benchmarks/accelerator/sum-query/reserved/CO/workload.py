"""Count millimetre placements for one trim blank on one timber offcut."""


SOURCE = "sum((lot[1] - strip[1] + 1) * lot[2] * strip[2] * unit[2] * order[1] for order in orders for unit in modules if unit[0] == order[0] for strip in trims if strip[0] == unit[1] for lot in offcuts if lot[1] >= strip[1])"


def direct(data):
    orders = data["orders"]
    modules = data["modules"]
    trims = data["trims"]
    offcuts = data["offcuts"]
    return sum((lot[1] - strip[1] + 1) * lot[2] * strip[2] * unit[2] * order[1]
               for order in orders
               for unit in modules if unit[0] == order[0]
               for strip in trims if strip[0] == unit[1]
               for lot in offcuts if lot[1] >= strip[1])


def generate(seed, n):
    """Generate an order book, a two-level cutting list and reclaimed stock."""
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 rows per table")
    # Scale the high bits of a fixed integer recurrence for portable draws.
    state = seed & 0xffffffff

    def pick(size):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * size) >> 32

    def shuffle(items):
        for i in range(len(items) - 1, 0, -1):
            j = pick(i + 1)
            items[i], items[j] = items[j], items[i]
        return tuple(items)

    # Every cabinet design and module style has at least one detail row.
    # Other design choices reuse existing styles in unrelated assemblies.
    designs = max(1, n // 2)
    styles = max(1, n // 3)
    destinations = shuffle([i if i < styles else pick(styles) for i in range(n)])
    orders = []
    modules = []
    trims = []
    offcuts = []
    for i, style in enumerate(destinations):
        model = i if i < designs else pick(designs)
        orders.append((model, 1 + pick(5), i, pick(8)))
        modules.append((i % designs, style, 1 + pick(3), i // designs))
        # Nominal cut lengths include the saw allowance.
        length = 200 + 25 * pick(33)
        trims.append((i % styles, length, 1 + pick(2), i // styles))
        # Some reclaimed strips are catalogued at standard sizes, others
        # have irregular ends and are measured individually after squaring.
        if i % 12 == 0:  # A long rail from each incoming pallet.
            clear = 1050 + pick(201)
        elif pick(3):
            clear = 150 + pick(1101)
        else:
            clear = 200 + 25 * pick(33)
        offcuts.append((i, clear, 1 + pick(4), pick(12)))
    return {"orders": shuffle(orders), "modules": shuffle(modules),
            "trims": shuffle(trims), "offcuts": shuffle(offcuts)}
