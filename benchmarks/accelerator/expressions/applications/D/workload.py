"""Feasible layouts and offcut mass for six-piece cloth napkin sets."""


def _formula():
    feed = ("col", 0, 2)
    cut_area = ("col", 0, 3)
    usable, left, right, density = (("col", 1, i) for i in range(4))
    ordered, spares, leader = (("col", 2, i) for i in (1, 2, 3))
    full_width = ("+", usable, ("+", left, right))
    sets = ("+", ordered, spares)
    length = ("+", ("*", feed, sets), leader)
    offcuts = ("-", ("*", full_width, length), ("*", cut_area, sets))
    return "*", density, offcuts


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 <= n <= 8192")

    # A local integer recurrence keeps all draws independent of Python versions.
    state = (seed % 2147483646 + 1) * 48271 % 2147483647

    def draw(size):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * size // 2147483647

    layouts = []
    styles = (n + 1) // 2
    for style in range(styles):
        side = 35 + draw(22)
        for across in (2, 3):
            down = 6 // across
            # A one-centimetre gap separates adjacent panels within a set.
            width = across * side + across - 1
            feed = down * side + down - 1
            layouts.append((style, width, feed, 6 * side * side))

    rolls = []
    widths = (115, 137, 140, 150, 150, 160, 180)
    for _ in range(n):
        width = widths[draw(len(widths))]
        left, right = 1 + draw(3), 1 + draw(3)
        density = 165 + draw(31)
        rolls.append((width - left - right, left, right, density))

    orders = []
    sizes = (2, 4, 6, 8, 12, 12, 18, 24)
    for _ in range(n):
        style = draw(styles)
        quantity = sizes[draw(len(sizes))]
        spares = 1 if quantity >= 12 else 0
        leader = 10 + draw(21)
        orders.append((style, quantity, spares, leader))

    tables = (tuple(layouts[:n]), tuple(rolls), tuple(orders))
    edges = ((0, 1, "<=", 0), (0, 0, "==", 0))
    return tables, edges, 0, _formula()
