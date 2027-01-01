"""How many different titles sold at both bookshops?

Each shop records n sales using the same integer code for a given title.
The shops carry a shared catalog and separate local selections. A title
counts once if each shop sold at least one copy.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    shared = max(4, n // 3)
    local = max(2, n // 5)

    def sales(first_local):
        # Roughly two thirds of sales come from the shared catalog.
        log = []
        for _ in range(n):
            if rng.randrange(3) == 0:
                log.append(first_local + rng.randrange(local))
            else:
                log.append(rng.randint(1, shared))
        return log

    return sales(shared + 1), sales(shared + local + 1)


def total(first, second):
    return len(set(first).intersection(second))


def check(first, second):
    common = []
    for code in first:
        if code in second and code not in common:
            common.append(code)
    return len(common)
