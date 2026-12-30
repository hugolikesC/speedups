"""Rental skate sharpening tickets in intake order."""

import random


TITLE = "Rink sharpening queue by next rental and ice time"
DESCRIPTION = (
    "The rink fills an eight-pair sharpening rack in order of next rental start. "
    "For the same start, pairs with more ice time across their last four rentals "
    "come first, with intake order breaking any remaining ties."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for ticket in range(1, n + 1):
        start_minutes = 30 * rng.randint(1, 24)
        rentals = tuple(rng.choice((30, 45, 60, 75, 90, 120)) for _ in range(4))
        hollow = rng.choice(("3/8 in", "1/2 in", "5/8 in", "3/4 in"))
        rows.append((start_minutes, rentals, hollow, ticket))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -sum(row[1])


def limit(n):
    return min(n, 8)
