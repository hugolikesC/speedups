"""Inspection labor and wooden rack purchases for a tile game workshop."""

from random import Random as _Random


def _inspection(seed):
    rng = _Random(2 * seed)
    tiles = rng.choice((28, 36, 45, 55, 66))
    sample = rng.randint(3, 8)
    opening, closing = rng.randint(2, 5), rng.randint(1, 3)
    per_tile = rng.randint(2, 6)
    alignment = rng.randint(1, 5)
    return tiles, sample, opening, closing, per_tile, alignment


def curve(seed, n):
    """Inspection seconds for a lot, with full checks at both ends."""
    tiles, sample, opening, closing, per_tile, alignment = _inspection(seed)
    # A small lot can overlap both inspection windows. Count each set once.
    later = ("if", ">=", 0, 1, closing - n, tiles, sample)
    inspected = ("if", "<", 0, 1, -opening, tiles, later)
    # Aligning the inspection jig takes less time on each opening set.
    setup = ("if", "<", 0, 1, -opening,
             ("*", alignment, ("-", opening, "x")), 0)
    return n, ("+", ("*", per_tile, inspected), setup)


def curve_direct(seed, n):
    """Walk the inspection queue in production order."""
    tiles, sample, opening, closing, per_tile, alignment = _inspection(seed)
    seconds = 0
    for i in range(n):
        full_check = i < opening or n - i <= closing
        seconds += per_tile * (tiles if full_check else sample)
        seconds += max(opening - i, 0) * alignment
    return seconds


def _racks(seed):
    rng = _Random(2 * seed + 1)
    per_game = rng.choice((2, 4))
    initial = per_game * rng.randint(6, 35)
    growth = per_game * rng.randint(1, 3)
    yield_per_board = rng.choice((16, 20, 24, 30, 32))
    board_cents = rng.randrange(1800, 4601, 50)
    credit = rng.randint(10, 35)
    return initial, growth, yield_per_board, board_cents, credit


def rounded(seed, n):
    """Net board cost in cents for successively larger rack orders."""
    initial, growth, capacity, price, credit = _racks(seed)
    # Buy whole boards per order and sell the unused rack blanks.
    # Credit applies to capacity times boards minus the racks needed.
    c = (initial * credit, growth * credit, price - capacity * credit,
         0, 0, 0, 0, 0, 0, 0)
    return n, growth, initial + capacity - 1, capacity, c


def rounded_direct(seed, n):
    """Quote each order separately without carrying surplus into the next."""
    needed, growth, capacity, price, credit = _racks(seed)
    cents = 0
    for _ in range(n):
        boards, remainder = divmod(needed, capacity)
        cents += boards * price
        if remainder:
            cents += price - (capacity - remainder) * credit
        needed += growth
    return cents
