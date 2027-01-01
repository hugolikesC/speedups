"""Estimate thermal printer use for a festival shuttle's luggage tags.

Each bag gets a numbered tag and a matching claim stub. A digit's price is
the number of heated dots for both copies in a seven-segment font. The bars
do not overlap. Only serial digits count, with no leading zeros. A fresh
counter prints one zero for bag 0. An empty batch uses no dots.
"""
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # A new counter starts at zero. An active counter has up to six digits.
    places = rng.randint(0, 6)
    first = rng.randrange(10 ** places)
    thickness = rng.randint(1, 3)
    horizontal = 2 * thickness * rng.randint(5, 12)
    vertical = 2 * thickness * rng.randint(8, 16)
    # Horizontal and vertical bar counts for digits 0 through 9.
    bars = ((2, 4), (0, 2), (3, 2), (3, 2), (1, 3),
            (3, 2), (3, 3), (1, 2), (3, 4), (3, 3))
    prices = [h * horizontal + v * vertical for h, v in bars]
    return first, n, prices


def total(first, n, prices):
    return sum(prices[int(digit)]
               for number in range(first, first + n)
               for digit in str(number))


def check(first, n, prices):
    def before(stop):
        if stop == 0:
            return 0
        dots = prices[0]  # The single printed zero is counted separately.
        place = 1
        while place < stop:
            cycles, tail = divmod(stop, 10 * place)
            for digit, price in enumerate(prices):
                # Each digit occupies one run per cycle, plus part of the tail.
                count = cycles * place + min(place, max(0, tail - digit * place))
                if digit == 0:
                    count -= place  # Numbers below this place have no such digit.
                dots += count * price
            place *= 10
        return dots

    return before(first + n) - before(first)
