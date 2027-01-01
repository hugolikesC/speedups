"""Audit the sum of quoted prices in a label factory's price list, in cents.

The list starts with the largest order and drops one pack of three sheets
per line. Each quote includes printing per sheet and a setup fee for every
roll opened, even when the last roll is only partly used.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    sheets_per_roll = rng.choice((40, 48, 50, 64, 75, 80, 100, 125))
    roll_cents = rng.randint(85, 320)
    sheet_cents = rng.randint(4, 22)
    return 3 * n, sheets_per_roll, roll_cents, sheet_cents


def total(largest_order, sheets_per_roll, roll_cents, sheet_cents):
    cents = 0
    for sheets in range(largest_order, 0, -3):
        rolls = (sheets + sheets_per_roll - 1) // sheets_per_roll
        cents += rolls * roll_cents + sheets * sheet_cents
    return cents


def check(largest_order, sheets_per_roll, roll_cents, sheet_cents):
    orders = (largest_order + 2) // 3
    smallest_order = largest_order - 3 * (orders - 1)
    sheets = orders * (smallest_order + largest_order) // 2

    # Count how many orders need the first roll, then the second, and so on.
    rolls = 0
    for covered in range(0, largest_order, sheets_per_roll):
        rolls += 1 + (largest_order - covered - 1) // 3
    return sheets * sheet_cents + rolls * roll_cents
