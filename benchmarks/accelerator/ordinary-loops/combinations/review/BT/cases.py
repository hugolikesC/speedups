"""Inspection time in microseconds for printed carton numbers.

Carton zero has one digit. Empty ranges read no prices, while reaching a
minus sign fails conversion. A stop label need not be a count from the
first carton, and a descending run can pass zero on its last step.
"""


def batch(first, n, prices):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number))


def commuted(n, prices, *, first=0):
    return sum(prices[int(digit)] for number in range(first, n + first)
               for digit in str(number))


def descending(first, n, prices):
    return sum(prices[int(digit)] for number in range(first, first + n, -1)
               for digit in str(number))


def until(first, limit, prices):
    return sum(prices[int(digit)] for number in range(first, limit)
               for digit in str(number))


def other_origin(first, origin, n, prices):
    return sum(prices[int(digit)] for number in range(first, origin + n)
               for digit in str(number))


def inclusive(first, n, prices):
    return sum(prices[int(digit)] for number in range(first, first + n + 1)
               for digit in str(number))


def shortened(first, n, prices):
    return sum(prices[int(digit)] for number in range(first, n - first)
               for digit in str(number))


def cases():
    fees = (13, 2, 3, 5, 7, 11, 17, 19, 23, 29)
    return (
        (batch, (0, 1, list(fees)), {}),
        (batch, (0, 407, list(fees)), {}),
        (batch, (0, 0, []), {}),
        (batch, (10**9, 391, list(fees)), {}),
        (batch, (999, 2, list(fees)), {}),
        (batch, (999997, 421, [1] + [0] * 9), {}),
        (batch, (-2, 407, list(fees)), {}),
        (batch, (-7, 0, None), {}),
        (batch, (700, -404, list(fees)), {}),
        (batch, (100, 411, [0.25] + [1] * 9), {}),
        (batch, (8, 397, list(fees[:9])), {}),
        (commuted, (512, list(fees)), {"first": 100}),
        (commuted, (10, list(fees)), {}),
        (descending, (411, -412, list(fees)), {}),
        (descending, (411, -413, list(fees)), {}),
        (descending, (18, 396, list(fees)), {}),
        (until, (900, 1400, list(fees)), {}),
        (until, (901, 900, []), {}),
        (other_origin, (100, 7, 512, list(fees)), {}),
        (other_origin, (721, 11, 475, list(fees)), {}),
        (inclusive, (610, 390, list(fees)), {}),
        (shortened, (100, 600, list(fees)), {}),
    )
