"""Check digit totals when a loop copies each label before calling divmod.

The bound can be a later argument, a computed stop or a name that changes
after range captures it. Some totals also depend on more than the digit.
"""


def stamps(n, base=10, rate=2):
    total = 7
    for label in range(n):
        value = label
        while value:
            value, digit = divmod(value, base)
            total += 3 - 5 * digit + rate * digit ** 3
    return total


def rebate(base, stop):
    total = -4
    for index in range(stop):
        rest = index
        while rest:
            rest, unit = divmod(rest, base)
            total -= unit ** 2 - 2 * unit + 1
    return total


def inclusive(last, base):
    stop = last + 1
    total = 0
    for label in range(stop):
        value = label
        while value:
            value, digit = divmod(value, base)
            total += digit + 1
    return total


def declining(n, base):
    total = 0
    for label in range(n):
        value = label
        while value:
            value, digit = divmod(value, base)
            total += n * digit
        n -= 1
    return total


def with_quotient(n, base):
    total = 0
    for label in range(n):
        value = label
        while value:
            value, digit = divmod(value, base)
            total += digit + value
    return total


def last_pair(n, base):
    total = 0
    for label in range(n):
        value = label
        while value:
            value, digit = divmod(value, base)
            total += digit
    return total, label, digit


def cases():
    return (
        (stamps, (-12,), {}),
        (stamps, (0,), {}),
        (stamps, (1,), {"rate": None}),
        (stamps, (2, 0), {}),
        (stamps, (11,), {"rate": None}),
        (stamps, (True,), {}),
        (stamps, (12.0,), {}),
        (stamps, ("401",), {}),
        (stamps, (17, 2), {"rate": 0.5}),
        (stamps, (31, 2.5), {}),
        (stamps, (511, 2, -1), {}),
        (stamps, (512, 2, -1), {}),
        (stamps, (513, 2, -1), {}),
        (stamps, (1001,), {}),
        (stamps, (), {"rate": 0, "base": 36, "n": 1297}),
        (rebate, (10, 10), {}),
        (rebate, (10, 11), {}),
        (rebate, (7,), {"stop": 401}),
        (rebate, (), {"stop": 626, "base": 5}),
        (inclusive, (-1, 3), {}),
        (inclusive, (0, 3), {}),
        (inclusive, (728, 3), {}),
        (inclusive, (729, 3), {}),
        (declining, (3, 2), {}),
        (declining, (405, 10), {}),
        (with_quotient, (8, 8), {}),
        (with_quotient, (9, 8), {}),
        (with_quotient, (520, 8), {}),
        (last_pair, (0, 10), {}),
        (last_pair, (1, 10), {}),
        (last_pair, (401, 10), {}),
    )
