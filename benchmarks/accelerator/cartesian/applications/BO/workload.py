"""Paper mass for combinations of postcard jobs, press layouts and stock."""

from random import Random


def _order(rng):
    # A lot contains 120 cards. Reserve whole lots for larger orders.
    size = rng.choice((20, 20, 50, 100, 500))
    lots = rng.randint(1, size)
    spares = lots * rng.choice((0, 1, 2, 3, 5)) // 100
    front = rng.choice((1, 2, 4, 4, 4))
    back = rng.choice((0, 0, 1, front))
    return lots, spares, front, back


def _layout(rng):
    # A 100 by 150 mm card has 3 mm of bleed on each edge.
    grids = ((2, 2), (3, 2), (4, 2), (4, 3), (5, 3), (5, 4), (6, 4))
    across, down = rng.choice(grids)
    gap = rng.choice((0, 2, 4))
    width = 106 * across + gap * (across - 1) + 2 * rng.randint(4, 12)
    height = 156 * down + gap * (down - 1) + rng.randint(16, 28)
    sheets_per_lot = 120 // (across * down)
    setup_sheets = rng.randint(6, 12) + across + down
    return width, height, sheets_per_lot, setup_sheets


def _stock(rng):
    basis = rng.choice((200, 230, 250, 280, 300, 320, 350))
    coating = rng.choice((0, 0, 8, 12, 16))
    trim = rng.randint(0, 5)
    # Coated stocks get extra sheets for ink adjustment.
    sheets_per_plate = rng.randint(3, 8) + (2 if coating else 0)
    return basis, coating, trim, sheets_per_plate


def _mass():
    lots, spare, front, back = (("col", 0, i) for i in range(4))
    width, height, per_lot, fixed = (("col", 1, i) for i in range(4))
    basis, coat, trim, per_plate = (("col", 2, i) for i in range(4))

    production = ("*", ("+", lots, spare), per_lot)
    setup = ("+", fixed, ("*", ("+", front, back), per_plate))
    allowance = ("*", 2, trim)
    area = ("*", ("+", width, allowance), ("+", height, allowance))
    per_sheet = ("*", area, ("+", basis, coat))
    return ("*", ("+", production, setup), per_sheet)


def generate(seed, n):
    """Return order, layout and stock samples with a mass formula in micrograms."""
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 orders")
    rng = Random(seed)
    orders = tuple(_order(rng) for _ in range(n))
    layouts = tuple(_layout(rng) for _ in range((n + 11) // 12))
    stocks = tuple(_stock(rng) for _ in range((n + 5) // 6))
    return (orders, layouts, stocks), _mass()
