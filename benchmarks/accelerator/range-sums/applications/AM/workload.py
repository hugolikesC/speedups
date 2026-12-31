"""Postcard-seconds spent in the queue before each batch starts setup."""

from random import Random


def generate(seed, n):
    """Describe n batches ordered from smallest to largest on one press."""
    rng = Random(seed)
    first_sheets = rng.randint(5, 25)
    extra_sheets = rng.randint(1, 5)
    seconds_per_sheet = rng.randint(1, 3)
    setup_seconds = rng.choice((10, 20, 30, 40))

    # Each sheet yields four postcards. Every earlier batch holds the press
    # through its own setup and printing while the current batch waits.
    cards = ('+', 4 * first_sheets, ('*', 4 * extra_sheets, ('var', 0)))
    seconds = ('+', setup_seconds + seconds_per_sheet * first_sheets,
               ('*', seconds_per_sheet * extra_sheets, ('var', 1)))
    return ((n,), (0, 1)), ('*', cards, seconds)


def direct(bounds, expr):
    """Sum the waiting contribution of each earlier batch separately."""
    _, cards, seconds = expr
    first_cards, added_cards = cards[1], cards[2][1]
    first_seconds, added_seconds = seconds[1], seconds[2][1]
    offset, slope = bounds[1]
    total = 0
    for batch in range(bounds[0][0]):
        quantity = first_cards + added_cards * batch
        for earlier in range(offset + slope * batch):
            total += quantity * (first_seconds + added_seconds * earlier)
    return total
