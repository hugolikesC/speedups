"""Digit loops with shadowed divmod, unrelated counters and mismatched bases."""


def charge(n, base, rate):
    total = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            total += rate * digit**3 - digit
    return total


def split(n, base):
    total = 3
    for value in range(n):
        left = value
        while left:
            digit = left % base
            left //= base
            total += digit**2 - 3 * digit + 1
    return total


def shadowed(n, base, divmod):
    total = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            total += digit
    return total


def fixed_counter(n, base, start):
    total = 0
    for value in range(n):
        left = start
        while left:
            left, digit = divmod(left, base)
            total += digit + 1
    return total


def original_remainder(n, base):
    total = 0
    for value in range(n):
        left = value
        while left:
            digit = value % base
            left //= base
            total += digit
    return total


def mixed(n, base, step):
    total = 0
    for value in range(n):
        left = value
        while left:
            digit = left % base
            left //= step
            total += digit**2
    return total


def cases():
    return (
        (charge, (0, 2, 3), {}),
        (charge, (1, 8, None), {}),
        (charge, (513, 2, -3), {}),
        (charge, (410, 10), {"rate": 0.25}),
        (charge, (400, 10, None), {}),
        (charge, (405, 0, 2), {}),
        (split, (1, 10), {}),
        (split, (513, 2), {}),
        (split, (400,), {"base": 36}),
        (split, (402, 0), {}),
        (shadowed, (1, 10, None), {}),
        (shadowed, (400, 10, None), {}),
        (shadowed, (402, 8), {"divmod": 3}),
        (shadowed, (410, 2, "divmod"), {}),
        (fixed_counter, (400, 10, 0), {}),
        (fixed_counter, (1, 10, 10), {}),
        (fixed_counter, (401, 2, 17), {}),
        (fixed_counter, (405, 10), {"start": 100}),
        (original_remainder, (11, 10), {}),
        (original_remainder, (403, 8), {}),
        (original_remainder, (513, 2), {}),
        (mixed, (400, 8, 8), {}),
        (mixed, (401, 8, 10), {}),
        (mixed, (401, 10, 8), {}),
        (mixed, (513, 3), {"step": 2}),
        (mixed, (409, 0, 10), {}),
    )
