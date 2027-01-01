"""Charge for the lit segments printed on each consecutive decimal label.

A large starting number can mean only two labels. Conversely, a short order
can contain hundreds of digits, and a default roll or a few sheets can put
the label count itself above 384. Label zero still needs its zero printed.
"""


def print_cost(first, n, prices):
    return sum(prices[int(d)] for i in range(first, first + n) for d in str(i))


def reorder(n, prices, first=0):
    return sum(prices[int(d)] for i in range(first, n + first) for d in str(i))


def roll(prices, /, *, first=0, n=500):
    return sum(prices[int(d)] for i in range(first, first + n) for d in str(i))


def sheets(first, pages, prices):
    return sum(prices[int(d)] for i in range(first, first + 24 * pages) for d in str(i))


def cases():
    prices = [6, 2, 5, 5, 4, 5, 6, 3, 7, 6]
    return [
        (print_cost, (10**15, 0, None), {}),
        (print_cost, (10**15 - 1, 2, prices[:]), {}),
        (print_cost, (0, 1, prices[:]), {}),
        (print_cost, (0, 383, prices[:]), {}),
        (print_cost, (0, 384, prices[:]), {}),
        (print_cost, (0, 385, prices[:]), {}),
        (print_cost, (1, 2000, prices[:]), {}),
        (print_cost, (10**14 - 2, 385, prices[:]), {}),
        # Every label in these three orders has exactly three digits.
        (reorder, (127, prices[:]), {"first": 100}),
        (reorder, (128, prices[:]), {"first": 100}),
        (reorder, (129, prices[:]), {"first": 100}),
        (reorder, (1024, prices[:]), {}),
        (roll, (prices[:],), {}),
        (roll, (tuple(prices),), {"first": 10**12, "n": 1}),
        (sheets, (0, 16, prices[:]), {}),
        (sheets, (0, 17, prices[:]), {}),
        (print_cost, (-3, -1, None), {}),
        (print_cost, (-1, 1, prices[:]), {}),
        (print_cost, (9, 385, prices[:9]), {}),
        (roll, (), {"prices": prices[:], "n": 1}),
    ]
