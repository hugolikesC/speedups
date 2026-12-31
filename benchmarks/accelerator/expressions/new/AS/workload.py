"""Price voluntary exchanges into contiguous seat blocks by destination class."""

# Full price and concession reduction in cents for each seating class.
_FARES = ((8800, 1800), (7200, 1500), (5000, 1200), (3300, 800))
_PREMIUMS = (-500, 0, 0, 0, 500, 1000, 1500)
_SIZES = (1, 1, 2, 2, 2, 2, 3, 3, 4, 4, 5, 6, 8, 10, 12)


def _draws(seed):
    """Give each call a reproducible integer sequence."""
    state = seed % 2147483646 + 1

    def choose(options):
        nonlocal state
        state = (48271 * state) % 2147483647
        return options[state % len(options)]

    return choose


def _availability(choose, performances):
    blocks, tariffs = [], []
    for show in range(1, performances + 1):
        premium = choose(_PREMIUMS)
        for category, (base, reduction) in enumerate(_FARES, 1):
            code = 10 * show + category
            full = base + premium
            tariffs.append((full, full - reduction, show, code))
            # Maximal contiguous runs within one price and sightline band.
            for _ in range(choose((2, 3, 4, 5, 6))):
                capacity = choose((1, 1, 2, 2, 2, 3, 4, 4, 5, 6, 8, 10, 14))
                rebate = choose((0, 0, 0, 0, 400, 700))
                blocks.append((category, code, rebate, capacity))
    return tuple(blocks), tuple(tariffs)


def _exchanges(choose, n):
    parties, receipts = [], []
    for reference in range(100_001, 100_001 + n):
        size = choose(_SIZES)
        reduced = choose(range(size + 1))
        full = size - reduced
        parties.append((full, reference, size, reduced))

        base, saving = choose(_FARES)
        face_value = size * (base + choose(_PREMIUMS)) - reduced * saving
        fee = choose((0, 100, 150, 250))
        voucher = min(face_value, choose((0, 0, 0, 1000, 2500, 5000)))
        card = face_value + fee - voucher
        receipts.append((reference, fee, voucher, card))
    # The box office sends the most recent receipts first.
    return tuple(parties), tuple(reversed(receipts))


def _adjustment():
    rebate = ("col", 0, 2)
    full, concession = ("col", 1, 0), ("col", 1, 1)
    regular_count, reduced_count = ("col", 2, 0), ("col", 2, 3)
    fee, voucher, card = ("col", 3, 1), ("col", 3, 2), ("col", 3, 3)
    regular = ("*", regular_count, ("-", full, rebate))
    reduced = ("*", reduced_count, ("-", concession, rebate))
    credit = ("-", ("+", card, voucher), fee)
    return ("-", ("+", regular, reduced), credit)


def generate(seed, n):
    """Return an inventory and a queue of n flexible exchange requests."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 exchange requests")
    choose = _draws(seed)
    tables = _availability(choose, (n + 127) // 128) + _exchanges(choose, n)
    edges = ((0, 1, "==", 3), (0, 3, ">=", 2), (2, 1, "==", 0))
    return tables, edges, 0, _adjustment()
