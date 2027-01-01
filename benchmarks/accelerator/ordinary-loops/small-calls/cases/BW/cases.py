"""Keyword-only sizes for print orders, panels and inspection strips.

A large record number says little about the work. Small or omitted bounds
can hide over 384 visits. A required record must still be supplied even
for an empty range, but an empty outer loop never evaluates the inner range.
"""


def labels(job=0, /, rate=3, *, quantity):
    return sum((serial + 1) * rate for serial in range(quantity))


def panels(*, rows=11, rate=2, columns=35, revision=0):
    amount = 0
    for row in range(rows):
        for col in range(columns):
            amount += (row + 1) * (col + 1) * rate
    return amount


def strip(rate=4, *, low=-192, high=193, record, spacing=1):
    amount = 0
    for offset in range(low, high, spacing):
        amount += rate * (offset ** 2 + 1)
    return amount


def square(*, side, rate=5, style=0):
    return sum(rate * (x + y + 1) for x in range(side) for y in range(side))


def cases():
    return [
        (labels, (), {"quantity": 383}),
        (labels, (17,), {"quantity": 384}),
        (labels, (), {"quantity": 385, "rate": -2}),
        (labels, (10**12,), {"quantity": 2}),
        (labels, (5, 4), {"quantity": 385, "rate": 4}),
        (labels, (9,), {}),
        (labels, (), {"job": 12, "quantity": 1}),
        # The two default dimensions give 385 visits.
        (panels, (), {}),
        (panels, (), {"columns": 24, "rows": 16}),
        (panels, (), {"rows": 385, "columns": 0}),
        (panels, (), {"rows": 0, "columns": None, "revision": [3]}),
        (panels, (), {"rows": 1, "columns": None, "revision": [3]}),
        (panels, (), {"rate": -1, "columns": 80, "rows": 32}),
        # Both endpoints are small, including on the descending strip.
        (strip, (), {"record": 7}),
        (strip, (3,), {"spacing": -1, "high": -192, "record": 10**9, "low": 192}),
        (strip, (), {"low": 0, "high": 0, "record": 2, "spacing": 0}),
        (strip, (), {"low": 0, "high": 0}),
        (square, (), {"side": 19, "style": 7}),
        (square, (), {"side": 20}),
        (square, (), {"side": 20.0}),
    ]
