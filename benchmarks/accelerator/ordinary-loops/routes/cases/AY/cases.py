"""Digit charges with different stopping rules for a label or a whole batch."""


def full(n, base, fee):
    total = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            total += fee - digit**2
    return total


def split(n, base):
    total = 0
    for label in range(n):
        value = label
        while value:
            digit = value % base
            value //= base
            total += 1 - digit**3
    return total


def omit_leading(n, base):
    total = 0
    for value in range(n):
        while value >= base:
            value, digit = divmod(value, base)
            total += 1 - digit**3
    return total


def keep_prefix(n, base, limit):
    total = 0
    for value in range(n):
        while value and value > limit:
            value, digit = divmod(value, base)
            total += 1 - digit**3
    return total


def guard_label(n, base, marker):
    total = 0
    for value in range(n):
        while value and value % base != marker:
            digit = value % base
            value //= base
            total += 1 - digit**3
    return total


def stop_label(n, base, marker):
    total = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            if digit == marker:
                break
            total += 1 - digit**3
    return total


def stop_batch(n, base, limit):
    total = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            if digit == 0 and value >= limit:
                return total
            total += 1 - digit**3
    return total


def cases():
    tests = [
        (full, (0, 8, None), {}),
        (full, (1, 10, None), {}),
        (full, (2, 10, None), {}),
        (full, (2, 0, 3), {}),
        (full, (512, 2), {"fee": -3}),
        (full, (405, 7, 0.5), {}),
        (split, (400.0, 10), {}),
        (split, (True, 8), {}),
        (keep_prefix, (1, 10, None), {}),
        (keep_prefix, (2, 10, None), {}),
        (stop_batch, (10, 10, None), {}),
        (stop_batch, (11, 10, None), {}),
    ]
    for n in (10, 11, 385, 1000):
        tests.append((split, (n, 10), {}))
        tests.append((omit_leading, (n, 10), {}))
    for limit in (0, True, 9, 99, 511, None):
        tests.append((keep_prefix, (512, 10), {"limit": limit}))
    for marker in (0, 1, 6, 7, "0"):
        tests.append((guard_label, (490, 7, marker), {}))
        tests.append((stop_label, (490, 7, marker), {}))
    # The first zero with a remaining prefix of at least 43 is in 430.
    for n in (430, 431, 432, 900):
        tests.append((stop_batch, (n, 10, 43), {}))
    return tests
