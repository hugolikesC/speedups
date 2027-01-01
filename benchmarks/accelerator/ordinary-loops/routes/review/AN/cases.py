"""Check when a quotient update can move past a digit charge.

Adding a saved remainder before or after // gives the same sum. Computing
the remainder after // drops the lowest digit, while parallel assignment
reads both operands before updating either. True division can preserve the
numeric sum yet change its type, or retain fractions for many more steps.
The tiny /= example reaches zero by binary floating-point underflow.
"""


def charge_first(n, base):
    total = 0
    for value in range(n):
        while value:
            digit = value % base
            total += digit
            value //= base
    return total


def divide_first(n, base):
    total = 0
    for label in range(n):
        value = label
        while value != 0:
            digit = value % base
            value = value // base
            total += digit
    return total


def paired(n, base):
    total = 0
    for value in range(n):
        while value > 0:
            value, digit = divmod(value, base)
            total += digit
    return total


def simultaneous(n, base):
    total = 0
    for value in range(n):
        while value:
            digit, value = value % base, value // base
            total += digit
    return total


def shifted(n, base):
    total = 0
    for value in range(n):
        while value:
            value //= base
            digit = value % base
            total += digit
    return total


def separate_bases(n, modulus, divisor):
    total = 0
    for value in range(n):
        while value:
            digit = value % modulus
            value //= divisor
            total += digit
    return total


def integral_float(n, base):
    total = 0
    for value in range(n):
        while value:
            digit = value % base
            value = (value - digit) / base
            total += digit
    return total


def fractional(n, base):
    total = 0
    for value in range(n):
        while value:
            digit = value % base
            value /= base
            total += digit
    return total


def cases():
    return (
        (charge_first, (1001, 10), {}),
        (divide_first, (1001,), {"base": 10}),
        (paired, (1001, 10), {}),
        (simultaneous, (1001, 10), {}),
        (shifted, (1001, 10), {}),
        (charge_first, (513, 2), {}),
        (divide_first, (513, 2.0), {}),
        (separate_bases, (513, 10, 2), {}),
        (separate_bases, (513, 2, 10), {}),
        (integral_float, (10, 10), {}),
        (integral_float, (11, 10), {}),
        (integral_float, (1001, 10), {}),
        (fractional, (3, 16), {}),
        (charge_first, (1, 0), {}),
        (charge_first, (501, 0), {}),
        (separate_bases, (501, 10, 0), {}),
    )
