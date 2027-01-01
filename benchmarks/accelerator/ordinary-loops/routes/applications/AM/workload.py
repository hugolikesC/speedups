"""Budget ink drops for a roll of decimal serial labels.

Position zero is a blank leader. Positions 1 through n-1 carry their
numbers without leading zeros. Each framed digit has a tally of dots
beneath it equal to its value. Print settings specify drops per framed
digit and drops per dot. A printed zero uses a frame and no dots.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    cell_drops = rng.randint(45, 96)
    dot_drops = rng.randint(2, 8)
    return n, cell_drops, dot_drops


def total(n, cell_drops, dot_drops):
    result = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, 10)
            result += cell_drops + dot_drops * digit
    return result


def check(n, cell_drops, dot_drops):
    """Count cells and dots separately, one decimal place at a time."""
    cells = dots = 0
    place = 1
    while place < n:
        # This position first needs a cell on the label numbered place.
        cells += n - place
        # A complete cycle contributes (0 + ... + 9) * place dots.
        # Leading zeros contribute no dots, so we can count from zero.
        cycles, rest = divmod(n, 10 * place)
        digit, tail = divmod(rest, place)
        dots += (45 * cycles + digit * (digit - 1) // 2) * place + digit * tail
        place *= 10
    return cells * cell_drops + dots * dot_drops
