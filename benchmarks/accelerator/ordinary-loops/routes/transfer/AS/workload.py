"""Estimate milling time in milliseconds for consecutive block codes.

A digit d calls for a cubic pocket of side d millimetres. Advancing to
the next cell takes a fixed time even for a zero digit. Code zero marks
the blank reference block and has no cells. Jobs vary the code base, the
indexing delay and the cutting time per cubic millimetre.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    return n, rng.choice((4, 6, 8, 10)), rng.randint(80, 300), rng.randint(5, 25)


def total(n, base, index_ms, cut_ms):
    result = 0
    for value in range(n):
        while value:
            digit = value % base
            result += index_ms + cut_ms * digit**3
            value //= base
    return result


def check(n, base, index_ms, cut_ms):
    cells = volume = 0
    place = 1
    while place < n:
        # Only codes starting at this place value have the cell.
        cells += n - place
        # A nonzero digit occurs in blocks of length place, with at
        # most one incomplete block at the end of the run.
        cycles, tail = divmod(n, base * place)
        for side in range(1, base):
            count = cycles * place + min(place, max(0, tail - side * place))
            volume += count * side * side * side
        place *= base
    return cells * index_ms + volume * cut_ms
