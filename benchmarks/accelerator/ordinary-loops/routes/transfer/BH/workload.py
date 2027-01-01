"""Quote the painting bill in cents for a batch of n locker plaques.

The shop leaves plaque zero blank and paints the numbers 1 through n - 1
in decimal without leading zeros. The price per digit varies by order.
Every painted position costs the same, so 100 incurs three charges.
"""

from random import Random


def generate(seed, n):
    cents_per_digit = 5 * Random(seed).randint(15, 65)
    return n, cents_per_digit


def total(n, cents_per_digit):
    result = 0
    for number in range(n):
        while number:
            number, _ = divmod(number, 10)
            result += cents_per_digit
    return result


def check(n, cents_per_digit):
    """The hundreds position, for example, appears on plaques 100 to n - 1."""
    place = 1
    positions = 0
    while place < n:
        positions += n - place
        place *= 10
    return positions * cents_per_digit
