"""How many picolitres of ink will a factory use to number n motor housings?

The print head draws decimal serials in a seven-segment font. The seed
sets the drops per horizontal and vertical stroke, the volume per drop
and whether production starts at zero or resumes at a later serial.
There is no leading padding. Serial 0 prints one digit. An empty run
uses no ink. The estimate excludes cleaning and test prints.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.choice((0, rng.randint(1, 999999)))
    horizontal = rng.randint(5, 10)
    vertical = rng.randint(8, 16)
    drop_pl = rng.randint(20, 55)
    # Horizontal and vertical segment counts for the digits 0 through 9.
    strokes = ((2, 4), (0, 2), (3, 2), (3, 2), (1, 3),
               (3, 2), (3, 3), (1, 2), (3, 4), (3, 3))
    prices = [(h * horizontal + v * vertical) * drop_pl for h, v in strokes]
    return n, first, prices


def total(n, first, prices):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number))


def _ink_before(stop, prices):
    """Count each decimal place separately for serials below stop."""
    if stop <= 0:
        return 0
    ink = prices[0]  # The single printed zero on serial 0.
    place = 1
    while place < stop:
        # At the tens place, for instance, each digit lasts ten serials.
        cycles, tail = divmod(stop, 10 * place)
        ink += cycles * place * sum(prices)
        for digit, price in enumerate(prices):
            ink += min(place, max(0, tail - digit * place)) * price
        # The first block of zeros at this place is leading padding.
        ink -= place * prices[0]
        place *= 10
    return ink


def check(n, first, prices):
    return _ink_before(first + n, prices) - _ink_before(first, prices)
