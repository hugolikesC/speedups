"""Count decimal digits displayed when listing the integers 1 through n.

Each number appears once, without leading zeros or separators. The input
n is a nonnegative integer. An empty list displays zero digits.
"""


def generate(seed, n):
    """The upper limit fixes the entire input, so the seed has no effect."""
    return (n,)


def total(n):
    # A number has a tens digit exactly when it is at least 10.
    # The same rule works for the units, hundreds and every higher place.
    digits = 0
    place = 1
    while place <= n:
        digits += n - place + 1
        place *= 10
    return digits


def check(n):
    return sum(len(str(number)) for number in range(1, n + 1))
