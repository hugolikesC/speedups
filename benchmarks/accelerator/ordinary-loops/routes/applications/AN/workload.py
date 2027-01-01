"""Cost in cents to make binary labels for storage bins numbered 0 through n-1.

Each positive label has one punched slot per bit, without leading zeros.
A coloured tab fills each slot representing a one. Bin zero gets a blank
strip. The seed varies the quoted prices for punching slots and fitting tabs.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    slot_cents = rng.randint(1, 6)
    tab_cents = rng.randint(2, 12)
    return n, slot_cents, tab_cents


def total(n, slot_cents, tab_cents):
    result = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, 2)
            result += slot_cents + digit * tab_cents
    return result


def check(n, slot_cents, tab_cents):
    slots = tabs = 0
    place = 1
    while place < n:
        # The first bin with a slot in this position is numbered place.
        slots += n - place
        # The bit alternates between blocks of place zeros and place ones.
        cycles, tail = divmod(n, 2 * place)
        tabs += cycles * place + max(0, tail - place)
        place *= 2
    return slots * slot_cents + tabs * tab_cents
