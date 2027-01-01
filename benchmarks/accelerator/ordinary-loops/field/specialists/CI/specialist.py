"""Price consecutive decimal serials one digit position at a time.

Each position repeats the ten prices in equal runs. Subtract the cost up
to the first serial from the cost through the last, including both partial
runs. Once the remaining digits agree, every label shares that prefix.
The number of steps depends only on the length of the serials.
"""

from itertools import accumulate


def total(n, first, prices):
    if n <= 0:
        return 0
    if first < 0:
        raise ValueError("Serial numbers must be nonnegative")

    # All labels have a units digit, even zero. A short batch may stay
    # in one group of ten and need no cumulative price table.
    left, skip = divmod(first, 10)
    if skip + n <= 10:
        cents = sum(prices[skip:skip + n])
    else:
        right, last_digit = divmod(first + n - 1, 10)
        take = last_digit + 1
        prefix = list(accumulate(prices, initial=0))
        cycle = prefix[10]
        cents = (right - left) * cycle + prefix[take] - prefix[skip]

        place = 10
        while left != right:
            left, start = divmod(left, 10)
            right, end = divmod(right, 10)
            # Each whole digit run spans 'place' labels. At the endpoints
            # skip and take count labels within their respective runs.
            cents += place * ((right - left) * cycle + prefix[end] - prefix[start])
            cents += take * prices[end] - skip * prices[start]
            if place > first:
                # Labels smaller than this place have no leading zero.
                cents -= (place - first) * prices[0]
            skip += start * place
            take += end * place
            place *= 10

    while left:
        left, digit = divmod(left, 10)
        cents += n * prices[digit]
    return cents
