"""Check catalog measurements using exact fractions and explicit examples."""

from fractions import Fraction
from math import ceil
import re

import application


def _check(items):
    assert type(items) is tuple
    expected = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    for result in (expected, actual):
        assert all(type(s) is str and 1 <= len(s) <= 128 and s.isascii() for s in result)
    assert actual == expected
    return actual


def _measurements(items, seed, n):
    assert len(items) == n == len(set(items))
    assert application.unique(seed, n) == items
    answers = _check(items)
    converted = {}
    for item, answer in zip(items, answers):
        assert type(item) is str and item.isascii() and item.isprintable()
        assert 1 <= len(item) <= 96
        sides = item.split(" x ")
        assert len(sides) == 3
        for axis, side in enumerate(sides):
            if side not in converted:
                assert re.fullmatch(r"[1-9][0-9]*(?: (?:[1357]/8|[13]/4|1/2))?", side)
                length = sum(map(Fraction, side.split()))
                converted[side] = length, str(ceil(length * Fraction(127, 5)))
            length = converted[side][0]
            if axis == 2:
                assert 1 <= length < 9
            else:
                assert 8 <= length < 40
        assert answer == " x ".join(converted[side][1] for side in sides) + " mm"


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    assert name == application.label()

    hand = ("10 x 15 x 5", "8 1/8 x 11 1/2 x 1 7/8",
            "12 3/4 x 16 5/8 x 2 1/4", "39 7/8 x 8 3/8 x 8 7/8")
    assert _check(hand) == ("254 x 381 x 127 mm", "207 x 293 x 48 mm",
                            "324 x 423 x 58 mm", "1013 x 213 x 226 mm")
    assert _check(()) == ()
    _check(hand[::-1] + hand * 3 + hand[1:3])
    large = []
    for seed in (1, 2):
        for n in (0, 1, 11, 257, 8192):
            batch = application.unique(seed, n)
            _measurements(batch, seed, n)
        large.append(batch)
    left, right = large
    assert left != right and left[0] != right[0]
    _check(left[1::2] + left[::2])
    _check(right[::-1])
    mixed = tuple(value for pair in zip(left[:127], right[-127:]) for value in pair)
    _check(mixed + mixed[::-1] + (right[12],) * 96 + hand)
    assert _check(hand) == tuple(map(application.convert, hand))
    print("PASS exact dimensions, both 8192-item sets, permutations, repeats and mixed inputs")


if __name__ == "__main__":
    main()
