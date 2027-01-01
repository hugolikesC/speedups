"""Sum the decimal digit values of the integers from zero through n - 1.

The count n specifies how many consecutive integers to include. Each digit
contributes its face value regardless of position, so 12 contributes 3.
"""


def generate(seed, n):
    """The count alone determines the sequence for every seed."""
    return (n,)


def total(n):
    digit_sum = 0
    for number in range(n):
        while number:
            number, digit = divmod(number, 10)
            digit_sum += digit
    return digit_sum


def check(n):
    """Read the digits from the decimal representation instead."""
    return sum(int(digit) for number in range(n) for digit in str(number))
