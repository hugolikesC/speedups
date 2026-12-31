"""Folded sheets for two-volume chapter selections in a bindery catalogue."""

from random import Random


def _paper(teams, participants, sheets):
    last, split, first = ("var", 0), ("var", 1), ("var", 2)
    shared_length = ("+", ("-", split, first), 1)
    personal_length = ("-", last, split)
    shared = ("*", teams, ("+", 1, ("*", sheets, shared_length)))
    personal = ("*", participants, ("+", 1, ("*", sheets, personal_length)))
    return ("+", shared, personal)


def generate(seed, n):
    rng = Random(seed)
    teams = 3 + rng.getrandbits(3)
    participants = teams * (2 + rng.getrandbits(2))
    sheets = 2 + rng.getrandbits(2)
    return ((n,), (0, 1), (1, 0, 1)), _paper(teams, participants, sheets)


def direct(bounds, expr):
    """Count each contiguous order and each internal division separately."""
    (stop,), (offset, stride), (start, a, b) = bounds
    _, shared, personal = expr
    _, teams, (_, shared_title, (_, shared_stock, _)) = shared
    _, people, (_, personal_title, (_, personal_stock, _)) = personal
    total = 0
    for last in range(stop):
        for split in range(offset + stride * last):
            workbooks = people * (personal_title + personal_stock * (last - split))
            for first in range(start + a * last + b * split):
                total += teams * (shared_title + shared_stock * (split - first + 1)) + workbooks
    return total
