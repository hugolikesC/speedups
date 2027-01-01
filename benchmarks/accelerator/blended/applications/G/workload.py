"""Total parking quotes in cents for departures 0 through n-1 minutes after entry.

A car park checks its tariff for a fixed arrival time. Drop-offs within the
grace period are free. Longer stays pay from entry for each started block.
Blocks beyond the first hour or two cost extra. Some sites also charge a
flat gate fee when the driver leaves after the attendant's shift ends.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    block = rng.choice((10, 12, 15, 20, 30))
    grace = rng.choice((5, 7, 10, 12))
    regular_blocks = rng.choice((60, 120)) // block
    rate = block * rng.randrange(3, 9)
    extra = block * rng.randrange(1, 4)

    premium = (
        "if", "y", ">", 0, 1, -regular_blocks,
        ("*", extra, ("-", "y", regular_blocks)), 0,
    )
    meter = ("+", ("*", rate, "y"), premium)
    quote = ("if", "x", "<=", 0, 1, -grace, 0, meter)
    if rng.randrange(2):
        minutes_to_close = rng.randrange(90, 241)
        gate_fee = rng.choice((250, 400, 500, 750))
        gate = ("if", "x", ">", 0, 1, -minutes_to_close, gate_fee, 0)
        quote = ("+", quote, gate)
    return n, 1, block - 1, block, quote


def direct(n, a, b, d, expr):
    """Price each possible stay using the two marginal block rates."""
    closing, gate_fee = n, 0
    if expr[0] == "+":
        _, expr, gate = expr
        closing, gate_fee = -gate[5], gate[6]

    grace = -expr[5]
    _, base, premium = expr[7]
    rate = base[1]
    regular_blocks = -premium[5]
    late_rate = rate + premium[6][1]

    total = 0
    for minutes in range(n):
        if minutes <= grace:
            continue
        blocks = (a * minutes + b) // d
        if blocks <= regular_blocks:
            total += blocks * rate
        else:
            total += regular_blocks * rate + (blocks - regular_blocks) * late_rate
        if minutes > closing:
            total += gate_fee
    return total
