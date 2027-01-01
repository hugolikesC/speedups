"""Estimate ink use for consecutive case numbers on office file tabs.

Each price counts the ink dots in one digit of a seven-segment label font.
The printer omits leading zeros. Case 0 takes one zero digit, and an empty
batch consumes no ink. The estimate covers only the printed case numbers.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # A new register can start at zero. Older ones have up to six digits.
    first = rng.randrange(10 ** rng.randint(0, 6))
    across = rng.randint(4, 10)
    down = rng.randint(5, 12)
    thickness = rng.randint(1, 3)
    # Horizontal and vertical bar counts for digits 0 through 9.
    bars = (
        (2, 4), (0, 2), (3, 2), (3, 2), (1, 3),
        (3, 2), (3, 3), (1, 2), (3, 4), (3, 3),
    )
    prices = [thickness * (h * across + v * down) for h, v in bars]
    return n, first, prices


def total(n, first, prices):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number))


def check(n, first, prices):
    def before(stop):
        if stop == 0:
            return 0
        dots = prices[0]  # Include the single printed zero separately.
        place = 1
        while place < stop:
            # At each place, digits cycle in blocks of 'place' numbers.
            cycles, tail = divmod(stop, 10 * place)
            blocks, remainder = divmod(tail, place)
            dots += cycles * place * sum(prices)
            dots += place * sum(prices[:blocks]) + remainder * prices[blocks]
            # The first block represents a missing leading digit.
            dots -= place * prices[0]
            place *= 10
        return dots

    return before(first + n) - before(first)
