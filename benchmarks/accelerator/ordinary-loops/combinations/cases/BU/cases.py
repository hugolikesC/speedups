"""Ink charges for serial labels, copy runs and reprints.

Argument binding comes before iteration. An empty job touches no prices.
A printed minus sign fails digit conversion, and missing prices can raise
different errors for mappings and sequences. Copy counts can exceed 64 bits.
"""


def dots(n, first, prices):
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number))


def standard(prices, /, n=391, *, first=0):
    return sum(prices[int(digit)] for number in range(first, n + first)
               for digit in str(number))


def copies(n, first, prices, *, multiplier):
    return sum(prices[int(digit)] * multiplier for number in range(first, first + n)
               for digit in str(number))


def reprint(n, first, prices):
    # Print the same identifier on every item.
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(first))


def extra_ink(n, first, prices):
    # A preprinted zero needs no extra ink.
    return sum(prices[int(digit)] for number in range(first, first + n)
               for digit in str(number) if digit != "0")


def cases():
    rates = (13, 4, 10, 11, 8, 12, 15, 7, 18, 14)
    scale = (1 << 83) + 29
    large = [p * scale + 1 for p in rates]
    mapping = {i: rates[i] for i in range(9, -1, -1)}
    return (
        (dots, (389, 0, list(rates)), {}),
        (dots, (), {"prices": large, "first": 999999997, "n": 391}),
        (standard, (list(rates),), {}),
        (standard, (list(rates),), {"first": 999, "n": 385}),
        (standard, (), {"prices": list(rates), "n": 390}),
        (standard, (list(rates), 386), {"n": 399}),
        (standard, (list(rates), 390, 0), {}),
        (dots, (385, None, list(rates)), {}),
        (dots, (391.0, 0, list(rates)), {}),
        (dots, (398, -2, list(rates)), {}),
        (dots, (-3, -5, None), {}),
        (dots, (1, 0, [13]), {}),
        (dots, (399, 0, list(rates[:-1])), {}),
        (dots, (398, 0, list(rates[:-1]) + [None]), {}),
        (dots, (388, 0, [0.25] * 10), {}),
        (dots, (401, 2, mapping), {}),
        (dots, (389, 0, {0: 9}), {}),
        (standard, (rates,), {"n": 385, "first": True}),
        (copies, (388, 1, list(rates)), {"multiplier": scale}),
        (copies, (390, 99, list(rates)), {"multiplier": -scale}),
        (reprint, (387, 100, list(rates)), {}),
        (extra_ink, (389, 90, list(rates)), {}),
    )
