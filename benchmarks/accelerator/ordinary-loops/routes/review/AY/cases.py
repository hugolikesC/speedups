"""Check that digit fees count interior zeros and omit absent leading digits.

The label zero contributes nothing to the unpadded loops. At a power of
the base, one new leading digit appears above a full run of real zeros.
The padded variant deliberately bills even the blank positions.
"""


def zero_stamps(n):
    total = -3
    for label in range(n):
        value = label
        while value != 0:
            value, digit = divmod(value, 4)
            # Subtracting this cubic charges six for zero and nothing else.
            total -= (digit - 1) * (digit - 2) * (digit - 3)
    return total


def binary_blanks(n, *, fee=-2):
    total = 0
    for value in range(n):
        while value > 0:
            digit = value % 2
            total += fee * (1 - digit)
            value //= 2
    return total


def balanced(n, base):
    total = 7
    for value in range(n):
        while value:
            digit = value % base
            value = value // base
            # A full block of digits sums to zero before removing padding.
            total += base - 1 - 2 * digit
    return total


def padded(n, width):
    total = 7
    for value in range(n):
        remaining = width
        while value or remaining > 0:
            value, digit = divmod(value, 10)
            total += 9 - 2 * digit
            remaining -= 1
    return total


def cases():
    tests = [(zero_stamps, (n,), {}) for n in (0, 1, 5, 1023, 1024, 1025)]
    tests.extend((binary_blanks, (n,), {}) for n in (511, 512, 513))
    tests.extend((balanced, (n, 10), {}) for n in (999, 1000, 1001))
    tests.extend([
        (binary_blanks, (513,), {"fee": 0.5}),
        (balanced, (730,), {"base": 9}),
        (padded, (1, 3), {}),
        (padded, (1001, 3), {}),
    ])
    return tests
