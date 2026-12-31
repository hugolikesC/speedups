"""Cumulative space occupied by drinking-glass orders awaiting dispatch."""


def generate(seed, n):
    """Build a warehouse ledger with n physical order lines."""
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 order lines")
    state = seed & 0xFFFFFFFF

    def draw(size):
        # Scale the same integer sequence on every supported Python version.
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state * size) >> 32

    shifts = (n + 7) // 8
    orders = max(1, n // 2)
    styles = (n + 15) // 16
    horizon = 8 * shifts
    # Day, shift within day, closing hour, reporting week.
    closes = tuple((s // 3 + 1, s % 3 + 1, 8 * (s + 1), s // 21 + 1)
                   for s in range(shifts))

    # Different glass designs can share a standard protective carton.
    boxes = ((275, 190, 142), (298, 207, 185), (325, 225, 235),
             (372, 288, 146), (380, 292, 194), (414, 326, 245))
    cartons = tuple((sku, *boxes[draw(len(boxes))]) for sku in range(styles))

    # Posting hour, staging lane, order number, signed movement.
    postings = []
    for order in range(orders):
        start = draw(horizon)
        finish = start + 9 + draw(40)
        lane = draw(12)
        postings.append((start, lane, order, 1))
        if finish <= horizon:
            postings.append((finish, lane, order, -1))
    postings.sort()

    # One line per order first, followed by additional packing lots.
    # Each lot earns one promotional carton per dozen purchased.
    sizes = (1, 2, 2, 3, 4, 6, 6, 8, 10, 12, 12, 13, 18, 24, 36, 48)
    lines = []
    for i in range(n):
        order = i if i < orders else draw(orders)
        sku = min(draw(styles), draw(styles))
        paid = sizes[draw(len(sizes))]
        lines.append((sku, paid, order, paid // 12))
    lines.sort(key=lambda line: line[2])

    tables = (closes, tuple(postings), tuple(lines), cartons)
    edges = ((0, 2, ">=", 0), (1, 2, "==", 2), (2, 0, "==", 0))
    elapsed = ("-", ("col", 0, 2), ("col", 1, 0))
    quantity = ("+", ("col", 2, 1), ("col", 2, 3))
    base = ("*", ("col", 3, 1), ("col", 3, 2))
    volume = ("*", ("*", base, ("col", 3, 3)), quantity)
    expr = ("*", ("*", elapsed, ("col", 1, 3)), volume)
    return tables, edges, 2, expr
