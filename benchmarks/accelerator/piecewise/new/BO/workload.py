"""Cost in cents of sharing a growing print queue between two presses."""

from random import Random


def _terms(seed):
    rng = Random(seed)
    first = rng.randint(12, 55)
    share = rng.randint(40, 75)
    setup = rng.randint(120, 360)
    rate = rng.randint(5, 12)
    partner_setup = rng.randint(250, 480)
    partner_rate = rate + rng.randint(2, 9)
    return first, share, setup, rate, partner_setup, partner_rate


def _quantity(value):
    # Build a constant expression using at most five base-million digits.
    if value <= 1_000_000:
        return value
    high, low = divmod(value, 1_000_000)
    return ("+", ("*", _quantity(high), 1_000_000), low)


def generate(seed, n):
    first, share, setup, rate, partner_setup, partner_rate = _terms(seed)
    total = n * (first + n - 1)
    capacity = (share * total + 99) // 100
    copies = ("+", first, ("*", 2, "x"))
    local = ("+", setup, ("*", rate, copies))
    partner = ("+", partner_setup, ("*", partner_rate, copies))

    # The final local job can straddle the capacity boundary. Reprice only
    # the overflow copies and charge both presses for setting up that job.
    through = ("*", ("+", "x", 1), ("+", first, "x"))
    overflow = ("-", through, _quantity(capacity))
    split = ("+", local, ("+", partner_setup, ("*", partner_rate - rate, overflow)))
    remaining = ("if", ">=", 1, first - 1, -capacity, partner, split)
    return n, ("if", "<=", 1, first + 1, first - capacity, local, remaining)


def direct(n, expr):
    local, remaining = expr[5:]
    _, setup, (_, rate, copies) = local
    _, partner_setup, (_, partner_rate, _) = remaining[5]
    capacity = -remaining[4]
    first, step = copies[1], copies[2][1]
    total = 0
    for x in range(n):
        count = first + step * x
        space = capacity - x * (first + x - 1)
        if count <= space:
            total += setup + rate * count
        elif space <= 0:
            total += partner_setup + partner_rate * count
        else:
            total += setup + partner_setup + rate * space + partner_rate * (count - space)
    return total
