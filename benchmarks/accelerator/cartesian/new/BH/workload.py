"""Compare two storage offers for festival vendors using standard totes."""

from random import Random


def _manifest(rng):
    delivered = rng.choice((6, 8, 10, 12, 16, 20, 24)) + rng.randrange(-1, 2)
    display = rng.randint((delivered + 2) // 3, (2 * delivered) // 3)
    refill = rng.randint(0, delivered - display)
    returned = rng.randint(0, (display + refill) // 2)
    return delivered, display, refill, returned


def _schedule(rng):
    # Absolute hours since delivery. Either end may involve overnight storage.
    opening = rng.choice((2, 3, 4, 14, 15, 16))
    trading = rng.randint(7, 12)
    restock = opening + trading // 2 + rng.randrange(-1, 2)
    closing = opening + trading
    collection = closing + rng.choice((1, 2, 3, 12, 13, 14))
    return opening, restock, closing, collection


def _quote(rng):
    hourly = rng.randint(6, 15)
    transfer = rng.randint(30, 70)
    # An event pass costs the equivalent of eight to fourteen tote-days.
    event_fee = hourly * 24 * rng.choice((8, 10, 12, 14))
    discounted = transfer - rng.choice((5, 10, 15, 20))
    return hourly, transfer, event_fee, discounted


def _add(*terms):
    result = terms[0]
    for term in terms[1:]:
        result = ("+", result, term)
    return result


def _comparison():
    stock, display, refill, returned = (("col", 0, k) for k in range(4))
    opening, restock, closing, collection = (("col", 1, k) for k in range(4))
    hourly, move, fee, reserved_move = (("col", 2, k) for k in range(4))

    morning = ("-", stock, display)
    afternoon = ("-", morning, refill)
    final = ("+", afternoon, returned)
    tote_hours = _add(
        ("*", stock, opening),
        ("*", morning, ("-", restock, opening)),
        ("*", afternoon, ("-", closing, restock)),
        ("*", final, ("-", collection, closing)),
    )
    transfers = _add(stock, display, refill, returned, final)
    metered = _add(("*", hourly, tote_hours), ("*", move, transfers))
    reserved = _add(fee, ("*", reserved_move, transfers))
    return "-", metered, reserved


def generate(seed, n):
    """Return independent manifest, timetable and price scenarios and a formula."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer from 1 to 8192")
    rng = Random(seed)
    tables = tuple(tuple(draw(rng) for _ in range(n))
                   for draw in (_manifest, _schedule, _quote))
    return tables, _comparison()
