"""Aggregate line-count gaps between shorter and longer pages."""

from operator import itemgetter, mul


SOURCE = "sum(longer[3] - shorter[3] for shorter in pages for longer in pages2 if shorter[3] < longer[3])"


def direct(data):
    pages = data["pages"]
    pages2 = data["pages2"]
    return sum(
        longer[3] - shorter[3]
        for shorter in pages
        for longer in pages2 if shorter[3] < longer[3]
    )


def specialist(data):
    first = data["pages"]
    second = data["pages2"]
    if not first or not second:
        return 0

    lines = itemgetter(3)
    low = sorted(map(lines, first))
    high = low if first is second else sorted(map(lines, second))
    n = len(low)
    if low is high or low == high:
        # The value at index i contributes positively i times and negatively
        # n - 1 - i times. Pairs of equal values would add zero.
        return sum(map(mul, range(1 - n, n, 2), low))

    if low[0] >= high[-1]:
        return 0
    if low[-1] <= high[0]:
        return n * sum(high) - len(high) * sum(low)

    count = subtotal = result = 0
    for length in high:
        while count < n and low[count] < length:
            subtotal += low[count]
            count += 1
        result += count * length - subtotal
    return result
