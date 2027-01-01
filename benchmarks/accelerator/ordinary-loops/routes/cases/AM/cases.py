"""Digit charges for serial labels with runs of zeros.

Label zero has no printed digits. Every position in a positive label
normally pays a fixed fee, even a zero between two nonzero digits.
Other printers price blanks separately, stop at the first blank, or
record the positions of interior zeros as part of the job.
"""


def fixed(n, base, fee):
    result = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            result += fee
    return result


def marked(n, base, fee, weight):
    result = 5
    for label in range(n):
        value = label
        while value:
            value, digit = divmod(value, base)
            result += fee + weight * digit
    return result


def credit(n):
    result = 0
    for label in range(n):
        value = label
        while value:
            digit = value % 10
            value //= 10
            result += 3 - digit**3
    return result


def blank_rate(n, base, fee, blank):
    result = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            result += fee if digit else blank
    return result


def stop_at_blank(n, base, fee):
    result = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            if digit == 0:
                break
            result += fee
    return result


def record_zeros(n, base, fee, events):
    result = 0
    for label in range(n):
        value = label
        position = 0
        while value:
            value, digit = divmod(value, base)
            if position and digit == 0:
                events.append((label, position))
            result += fee
            position += 1
    return result


def cases():
    sizes = (0, 1, 2, 10, 11, 100, 101, 102, 1000, 1001, 1002)
    tests = [(fixed, (n, 10, 3), {}) for n in sizes]
    # Include the power itself, then its successor with interior zeros.
    for base, exponent in ((2, 9), (4, 4), (7, 3), (16, 2), (36, 2)):
        power = base**exponent
        tests.append((marked, (power + 1, base, -2, 5), {}))
        tests.append((marked, (power + 2, base, -2, 5), {}))
    tests.extend([
        (credit, (11,), {}),
        (credit, (1002,), {}),
        (marked, (401, 10), {"fee": 7, "weight": 0}),
        (fixed, (515, 10, 0), {}),
        (fixed, (101, 10, True), {}),
        (fixed, (102, 10, 0.5), {}),
        (fixed, (1, 10, None), {}),
        (fixed, (2, 10, None), {}),
        (fixed, (8.0, 10, 3), {}),
        (blank_rate, (10, 10, 4, None), {}),
        (blank_rate, (11, 10, 4, None), {}),
        (blank_rate, (402, 10, 1, 0), {}),
        (stop_at_blank, (514, 2, 2), {}),
        (stop_at_blank, (1002, 10, 4), {}),
        (record_zeros, (100, 10, 2, ()), {}),
        (record_zeros, (101, 10, 2, ()), {}),
        (record_zeros, (1002, 10, 2), {"events": []}),
        (record_zeros, (66, 2, 1), {"events": [(0, 0)]}),
    ])
    return tests
