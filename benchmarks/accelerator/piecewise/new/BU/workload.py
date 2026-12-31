"""A scholarly press's share of a co-published series, in cents."""

from random import Random


def _contract(seed):
    rng = Random(seed)
    first = rng.randint(4, 11)
    editing = rng.randint(20, 55)
    percent = rng.randint(25, 70)
    cents = 4 * rng.randint(12, 30)
    design = 100 * rng.randint(320, 950)
    adaptation = 100 * rng.randint(40, 110)
    return first, editing, percent, cents, design, adaptation


def _constant(amount):
    """Write the cap with bounded literal leaves."""
    digits = []
    while amount > 1_000_000:
        amount, digit = divmod(amount, 1_000_000)
        digits.append(digit)
    for digit in reversed(digits):
        amount = ("+", ("*", amount, 1_000_000), digit)
    return amount


def generate(seed, n):
    first, editing, percent, cents, design, adaptation = _contract(seed)
    largest = first + max(0, n - 1)
    # A chapter takes editing minutes. Each unordered pair adds one minute.
    extra = 2 * editing - 1
    peak_minutes = largest * (largest + extra) // 2
    cap = peak_minutes * percent // 100
    twice = ("*", ("+", first, "x"), ("+", first + extra, "x"))

    # In units of one quarter of the minute rate, the press pays two
    # units per matched minute and four for each remaining minute.
    above = ("-", ("*", 2, twice), _constant(2 * cap))
    share = ("if", "<=", 1, 2 * first + extra, first * (first + extra) - 2 * cap,
             twice, above)
    cover = ("if", "==", 0, 1, 0, design, adaptation)
    return n, ("+", ("*", cents // 4, share), cover)


def direct(n, expr):
    _, (_, quarter_rate, share), cover = expr
    _, (_, first, _), (_, second, _) = share[5]
    twice_cap = first * second - share[4]
    design, adaptation = cover[5:]
    total = 0
    for x in range(n):
        units = (x + first) * (x + second)
        if units > twice_cap:
            units += units - twice_cap
        total += quarter_rate * units + (design if x == 0 else adaptation)
    return total
