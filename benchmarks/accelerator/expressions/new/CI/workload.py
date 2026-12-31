"""Compare lateral balance after one candidate carton placement."""


def generate(seed, n):
    """Create partial pallets, open positions and eligible carton orientations."""
    if not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 pallets")
    state = 1 + seed % 2147483646

    def draw(limit):
        nonlocal state
        state = (48271 * state) % 2147483647
        return state % limit

    pallets = []
    openings = []
    options = []
    for pallet in range(n):
        station = 1 + draw(6)
        first = draw(6)
        second = (first + 1 + draw(5)) % 6 if draw(3) == 0 else None
        remaining = 120
        moment = 0
        for position in range(6):
            row, column = divmod(position, 3)
            center = 40 * (column - 1)
            if position == first or position == second:
                openings.append((row, column, pallet, center))
            else:
                mass = 10 + draw(15)
                remaining -= mass
                moment += mass * center
        pallets.append((station, pallet, remaining, moment))

    for carton in range(n):
        mass = 8 + draw(33)
        bias = draw(11) - 5
        options.append((mass, carton, bias, 1))
        if draw(4) != 0:
            options.append((mass, carton, bias, -1))

    tables = tuple(pallets), tuple(openings), tuple(options)
    edges = ((0, 1, "==", 2), (0, 2, ">=", 0))
    offset = ("+", ("col", 1, 3), ("*", ("col", 2, 2), ("col", 2, 3)))
    final = ("+", ("col", 0, 3), ("*", ("col", 2, 0), offset))
    return tables, edges, 0, ("*", final, final)
