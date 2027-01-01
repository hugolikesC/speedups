"""Signed digit charges with separate remainder and quotient updates.

Moving a charge across division preserves a saved digit. Moving the
remainder across division drops the units digit and charges a leading
zero. A nonzero constant also makes skipped interior zeros observable.
"""


def signed(n, base, cubic=-2):
    score = 0
    for value in range(n):
        while value:
            digit = value % base
            value //= base
            score += cubic * digit**3 + 3 * digit**2 - 5 * digit - 4
    return score


def decimal(n):
    score = 0
    for label in range(n):
        value = label
        while value:
            digit = value % 10
            value //= 10
            score += 4 * digit - digit**2 - 3
    return score


def charge_first(n):
    score = 0
    for label in range(n):
        value = label
        while value:
            digit = value % 10
            score += 4 * digit - digit**2 - 3
            value //= 10
    return score


def divide_first(n):
    score = 0
    for label in range(n):
        value = label
        while value:
            value //= 10
            digit = value % 10
            score += 4 * digit - digit**2 - 3
    return score


def different_bases(n, base, divisor):
    score = 0
    for value in range(n):
        while value:
            digit = value % base
            value //= divisor
            score += 2 - 3 * digit
    return score


def quotient_charge(n, base):
    score = 0
    for value in range(n):
        while value:
            digit = value % base
            value //= base
            score += value - digit**2
    return score


def cases():
    calls = [
        (signed, (0, 10), {}),
        (signed, (1, 10), {"cubic": None}),
        (signed, (8, 2), {}),
        (signed, (37, 36), {}),
        (signed, (385, 10), {"cubic": -11}),
        (signed, (512, 2, -1), {}),
        (signed, (401,), {"base": 16, "cubic": 0}),
        (signed, (400, 10, -2.0), {}),
        (signed, (400, 10.0), {}),
        (signed, (400, 10, None), {}),
        (signed, (400, 0), {}),
        (signed, (400.0, 10), {}),
    ]
    for n in (2, 10, 11, 100, 101, 400):
        for fn in (decimal, charge_first, divide_first):
            calls.append((fn, (n,), {}))
    for base, divisor in ((10, 10), (10, 8), (8, 10), (2, 3)):
        calls.append((different_bases, (401, base, divisor), {}))
    for n in (10, 11, 401):
        calls.append((quotient_charge, (n, 10), {}))
    return calls
