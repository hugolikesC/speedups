"""Digit charges depend on which values survive a cursor update.

Zero takes no steps, but zero digits inside a number still incur the fee.
A copied cursor leaves the label intact. Parallel assignment reads the old
digit before writing the new one, even across labels. An uninitialized
digit raises UnboundLocalError only when the first positive label runs.
"""


def copied(n, /, base=2, *, fee=-3):
    total = 11
    for label in range(n):
        cursor = label
        while cursor != 0:
            cursor, digit = divmod(cursor, base)
            total += (digit - 2) ** 3 + fee
    return total


def charge_first(n, base):
    total = -7
    for cursor in range(n):
        while cursor > 0:
            digit = cursor % base
            total -= base - 2 * digit
            cursor //= base
    return total


def divide_first(n, base):
    total = 3
    for label in range(n):
        cursor = label
        while cursor:
            digit = cursor % base
            cursor = cursor // base
            total += digit ** 2 - 3 * digit + 1
    return total


def label_and_quotient(n, base):
    total = 0
    for label in range(n):
        cursor = label
        while cursor:
            cursor, digit = divmod(cursor, base)
            total += label - cursor + digit
    return total


def delayed(n, base, digit):
    total = 0
    for label in range(n):
        cursor = label
        while cursor:
            cursor, digit, total = cursor // base, cursor % base, total + digit
    return total


def overwritten(n, base):
    total = 5
    for label in range(n):
        cursor = label
        while cursor:
            cursor, total = divmod(cursor, base)
            total += 2 * total + 1
    return total


def read_before_write(n, base):
    total = 13
    for label in range(n):
        cursor = label
        while cursor:
            total += digit
            cursor, digit = divmod(cursor, base)
    return total


def cases():
    return [
        (copied, (0, 0), {}),
        (copied, (6, 3), {"fee": 4}),
        (copied, (512,), {}),
        (copied, (513,), {}),
        (copied, (1025, 32), {"fee": 5}),
        (copied, (531,), {"base": 36}),
        (copied, (531,), {"base": 37}),
        (copied, (531, 32.0), {}),
        (charge_first, (529, 23), {}),
        (charge_first, (530, 23), {}),
        (divide_first, (1001, 10), {}),
        (label_and_quotient, (513, 16), {}),
        (delayed, (513, 31), {"digit": 9}),
        (overwritten, (512, 8), {}),
        (read_before_write, (1, 10), {}),
        (read_before_write, (510, 10), {}),
    ]
