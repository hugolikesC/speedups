"""Forecast net usage credits for a subscription to a document preview service."""

from random import Random


def generate(seed, n):
    """Return a single subscription term, with day zero as the first day."""
    rng = Random(seed)
    first = rng.randint(12, 45)
    half_step = rng.randint(1, 4)
    included = rng.choice((250, 500, 750, 1000, 1500))
    intro = rng.randint(1, 3)
    regular = intro + rng.randint(1, 4)
    grant = rng.randint(25, 150)
    change = (n + 1) // 2

    # Usage increases by two half-steps each day. The two tests concern
    # cumulative previews through today and before today, respectively.
    daily = ("+", first, ("*", 2 * half_step, "x"))
    through = ("*", ("+", "x", 1), ("+", first, ("*", half_step, "x")))
    excess = ("-", through, included)
    after = ("if", ">=", half_step, first - half_step, -included, daily, excess)
    paid = ("if", "<=", half_step, first + half_step, first - included, 0, after)
    price = ("if", "<", 0, 1, -change, intro, regular)
    credit = ("if", "==", 0, 1, -change, -grant, 0)
    return n, ("+", ("*", paid, price), credit)


def direct(n, expr):
    """Charge daily overages and post the credit once if its day is in term."""
    _, (_, paid, price), credit = expr
    _, _, quadratic, linear, offset, daily, _ = paid[6]
    first, step = daily[1], daily[2][1]
    change, intro, regular = -price[4], price[5], price[6]
    total = credit[5] if 0 <= -credit[4] < n else 0
    for day in range(n):
        previews = first + step * day
        prior_excess = day * (quadratic * day + linear) + offset
        if prior_excess < 0:
            previews += prior_excess
            if previews <= 0:
                continue
        total += previews * (intro if day < change else regular)
    return total
