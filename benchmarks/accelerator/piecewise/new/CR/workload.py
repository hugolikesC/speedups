"""Material spending in cents for a staggered bookbinding workshop."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    opening = rng.randint(6, 24)
    planned = n * (2 * opening + n - 1) // 2

    # A shipment gets the discount if half the plan has already arrived.
    standard = rng.randint(58, 94)
    boards = ("if", ">=", 1, 2 * opening - 1, -planned,
              standard - rng.randint(5, 14), standard)

    # The illustrated run includes both dates. The plate is made once.
    first = n * rng.randint(1, 3) // 10
    last = n * rng.randint(6, 8) // 10
    plain = rng.randint(11, 19)
    paper = ("if", "<=", 1, -first - last, first * last,
             plain + rng.randint(8, 23), plain)
    plate = ("if", "==", 0, 1, -first, rng.randint(1800, 4200), 0)

    # Spools replace individually cut lengths from their delivery date.
    delivery = n * rng.randint(4, 5) // 10
    bulk = rng.randint(4, 8)
    thread = ("if", "<", 0, 1, -delivery, bulk + rng.randint(2, 5), bulk)

    unit = ("+", ("+", boards, paper), thread)
    return n, ("+", ("*", ("+", "x", opening), unit), plate)


def _days(start, stop, expr):
    _, materials, plate = expr
    _, quantity, prices = materials
    opening = quantity[2]
    _, sheets, thread = prices
    _, boards, paper = sheets
    half = (-boards[4] + 1) // 2
    discounted, standard = boards[5:]
    first = -plate[4]
    last = -paper[3] - first
    printed, plain = paper[5:]
    delivery = -thread[4]
    precut, bulk = thread[5:]

    supplied = start * (2 * opening + start - 1) // 2
    total = plate[5] if start <= first < stop else 0
    for day in range(start, stop):
        kits = opening + day
        rate = discounted if supplied >= half else standard
        rate += printed if first <= day <= last else plain
        rate += precut if day < delivery else bulk
        total += kits * rate
        supplied += kits
    return total


def direct(n, expr):
    return _days(0, n, expr)
