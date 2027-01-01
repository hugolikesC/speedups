"""Estimate the ink needed for page numbers in a print run.

A new book starts at page one. A reprint may start later. Each page
gets its decimal number once, without leading zeros. The ten calibration
values give picolitres per printed digit, in order from 0 to 9. The
answer is the total in picolitres, including zero for an empty run.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_page = 1 if rng.randrange(2) else rng.randint(2, 1200)
    ink_per_digit = [rng.randint(450, 1800) for _ in range(10)]
    return n, first_page, ink_per_digit


def total(n, first_page, ink_per_digit):
    return sum(
        ink_per_digit[int(digit)]
        for page in range(first_page, first_page + n)
        for digit in str(page)
    )


def check(n, first_page, ink_per_digit):
    # Tally digits arithmetically, then price each digit's whole print run.
    copies = [0] * 10
    for offset in range(n):
        number = first_page + offset
        while number >= 10:
            number, digit = divmod(number, 10)
            copies[digit] += 1
        copies[number] += 1
    return sum(count * ink for count, ink in zip(copies, ink_per_digit))
