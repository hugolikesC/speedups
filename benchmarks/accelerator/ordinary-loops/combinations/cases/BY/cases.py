"""Ink charges for decimal serial numbers, including the single zero stamp.

Swapping the addends of the stop leaves the run intact. Swapping the
start, reversing the interval with different endpoints, or moving a minus
sign inside the price lookup changes which impressions are charged.
"""


def ink(n, first, prices):
    return sum(prices[int(d)] for serial in range(first, first + n) for d in str(serial))


def commuted(n, first, prices):
    return sum(prices[int(d)] for serial in range(first, n + first) for d in str(serial))


def swapped(n, first, prices):
    return sum(prices[int(d)] for serial in range(n, first + n) for d in str(serial))


def descending(n, first, prices):
    return sum(prices[int(d)] for serial in range(first + n, first, -1) for d in str(serial))


def difference(n, first, prices):
    return sum(prices[int(d)] for serial in range(first, n - first) for d in str(serial))


def alternating(n, first, prices):
    return sum(prices[int(d)] for serial in range(first, first + n, 2) for d in str(serial))


def reverse_index(n, first, prices):
    return sum(prices[-int(d)] for serial in range(first, first + n) for d in str(serial))


def refund(n, first, prices):
    return sum(-prices[int(d)] for serial in range(first, first + n) for d in str(serial))


def shifted(n, first, prices):
    return sum(prices[int(d)] for serial in range(first, first + n) for d in str(serial + 1))


def skip_zero(n, first, prices):
    return sum(prices[int(d)] for serial in range(first, first + n)
               for d in str(serial) if d != "0")


def cases():
    prices = [9, 1, 7, 3, 8, 2, 6, 5, 4, 11]
    for fn in (ink, commuted, swapped, descending, alternating,
               reverse_index, refund, shifted, skip_zero):
        yield fn, (407, 987, prices.copy()), {}
    yield difference, (450, 23, prices.copy()), {}
    yield difference, (450, 987, prices.copy()), {}
    yield ink, (1, 0, prices.copy()), {}
    yield ink, (0, -1, None), {}
    yield ink, (2, -1, prices.copy()), {}
    yield ink, (4, 6, prices[:9]), {}
    yield ink, (7, 0, prices[:7]), {}
    yield ink, (2.0, 8, prices.copy()), {}
    yield commuted, (390,), {"first": 0, "prices": tuple(prices)}
    yield commuted, (391, 9999, [0.5] * 10), {}
    yield reverse_index, (1, 0, [13]), {}
    yield refund, (1, 0, [4]), {}
