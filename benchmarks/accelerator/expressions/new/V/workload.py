"""Compare paper stocks under alternative letter-post rate cards."""

from random import Random


def _rates(rng, count):
    for card in range(count):
        limits = rng.choice(((20, 50, 100), (25, 50, 80, 120), (30, 60, 100, 150)))
        # Each card has a base line and cumulative increments. Money is
        # recorded in tenths of a cent and weight in milligrams.
        yield card, 0, 10 * rng.randint(52, 91), 1
        for grams in limits:
            yield card, 1000 * grams, 10 * rng.randint(13, 45), 0


def _print_runs(rng, job):
    for _ in range(rng.choice((1, 1, 2))):
        subscribers = rng.randint(150, 15000)
        complimentary = rng.randint(0, 90)
        spoilage = rng.randint(5, 25) + (subscribers + complimentary) // 200
        yield job, subscribers, complimentary, spoilage


def _savings():
    increment, base = ("col", 0, 2), ("col", 0, 3)
    paper, sign = ("col", 1, 2), ("col", 1, 3)
    mailed = ("+", ("col", 2, 1), ("col", 2, 2))
    printed = ("+", mailed, ("col", 2, 3))
    postage = ("*", mailed, increment)
    # Charge paper once per variant and run, including spoiled copies.
    stock = ("*", base, ("*", printed, paper))
    return "*", sign, ("+", postage, stock)


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 through 8192 mail designs")
    rng = Random(seed)
    cards = tuple(_rates(rng, (n + 63) // 64))
    versions, runs = [], []
    for job in range(n):
        sheets = rng.choice((1, 2, 2, 3, 4, 6, 8, 12, 16, 20))
        envelope = rng.choice((5000, 7500, 10000, 15000))
        current = rng.choice((90, 100, 120))
        proposed = rng.choice((70, 80))
        price = current // 10 + rng.randint(2, 6)
        # A lightweight high-opacity stock can cost more per sheet.
        alternative = price + rng.choice((-2, -1, 0, 1, 2, 4))
        for gsm, unit, sign in ((current, price, 1), (proposed, alternative, -1)):
            # Each sheet is 1/16 square metre. Even grammages give exact mg.
            mass = envelope + sheets * gsm * 1000 // 16
            versions.append((job, mass, sheets * unit, sign))
        runs.extend(_print_runs(rng, job))
    tables = (cards, tuple(versions), tuple(runs))
    edges = ((0, 1, "<", 1), (1, 0, "==", 0))
    return tables, edges, 0, _savings()
