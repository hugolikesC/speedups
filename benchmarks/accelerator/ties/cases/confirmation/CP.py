"""A catalogue for choosing toy trains that fit a short platform."""

import random


TITLE = "Toy train sets by car count and coupled length"
DESCRIPTION = (
    "Shuffled toy train sets, including paint variants, sort by fewest cars "
    "behind the engine and then by shortest coupled length in tenths of a millimetre."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for code in range(1, n + 1):
        if rows and rng.randrange(16) == 0:
            # A new paint scheme retains the previous set's dimensions.
            _, engine, cars = rows[-1]
        else:
            count = rng.choices((1, 2, 3, 4, 5), weights=(2, 8, 78, 10, 2))[0]
            engine = rng.randint(900, 1800)
            cars = tuple(rng.randint(650, 1550) for _ in range(count))
        rows.append((code, engine, cars))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return len(row[2])


def secondary(row):
    return row[1] + sum(row[2])


def limit(n):
    return min(20, n)
