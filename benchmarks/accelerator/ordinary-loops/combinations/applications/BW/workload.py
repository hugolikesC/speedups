"""Budget ink drops for consecutive river survey sample labels.

A portable printer uses seven-segment digits. Each job specifies how many
drops draw a horizontal or vertical bar. A new survey starts at zero and a
return visit resumes the sequence. Labels have no leading zeros. Label 0
uses one zero digit and an empty batch uses no ink. Only the ID is printed.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.choice((0, rng.randrange(1, 1000), rng.randrange(1000, 1_000_000)))
    horizontal = rng.randint(24, 48)
    vertical = rng.randint(30, 66)
    # Horizontal and vertical bar counts for digits 0 through 9.
    bars = ((2, 4), (0, 2), (3, 2), (3, 2), (1, 3),
            (3, 2), (3, 3), (1, 2), (3, 4), (3, 3))
    prices = [h * horizontal + v * vertical for h, v in bars]
    return n, first, prices


def total(n, first, prices):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number))


def check(n, first, prices):
    # At position p, the digits repeat in runs of p equal digits.
    prefix = [0]
    for price in prices:
        prefix.append(prefix[-1] + price)
    end = first + n
    drops = prices[0] if first == 0 and n else 0
    p = 1
    while p < end:
        # Only labels >= p have this position. Subtract the missing prefix.
        for stop, sign in ((end, 1), (max(first, p), -1)):
            cycles, rest = divmod(stop, 10 * p)
            digit, tail = divmod(rest, p)
            drops += sign * (p * (cycles * prefix[10] + prefix[digit])
                             + tail * prices[digit])
        p *= 10
    return drops
