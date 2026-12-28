"""Home points for a seven-a-side penalty league standings board."""

from itertools import repeat
from operator import and_


def label():
    return "Home points in a seven-a-side penalty league"


def unique(seed, n):
    fixtures = []
    for i in range(n):
        # Each four-bit side field holds a review flag and three goal bits.
        home = (seed + 5 * i) % 16
        away = (seed // 16 + 3 * i + i // 16) % 16
        fixtures.append(((seed + i) << 8) | (home << 4) | away)
    return tuple(fixtures)


def convert(item):
    home = (item >> 4) & 7
    away = item & 7
    if home > away:
        return 3
    return 1 if home == away else 0


def fast(items):
    n = len(items)
    if n < 16:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    # Mask out the fixture number and both review flags. The remaining
    # byte is 16 * home + away, congruent to away - home modulo 17.
    scores = bytes(map(and_, items, repeat(0x77)))
    draw, win = b"\x01", b"\x03"
    period = draw + bytes(8) + win * 8
    table = period * 15 + draw
    return tuple(scores.translate(table))
