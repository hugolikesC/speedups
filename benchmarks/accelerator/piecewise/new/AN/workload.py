"""Count scalar operations in repeated frame-distance reports."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    landmarks = rng.randint(4, 32)
    minimum = rng.randint(3, 12)
    slots = rng.randint(256, 8192)

    # Frame x closes a prefix of x+1 frames. Each unordered pair consumes
    # six arithmetic operations per landmark per distance calculation.
    twice_pairs = ("*", "x", ("+", "x", 1))
    once = ("*", 3 * landmarks, twice_pairs)
    passes = ("if", "<=", 1, 1, -2 * slots, 1, 2)
    return n, ("if", "<", 0, 1, 1 - minimum, 0, ("*", once, passes))


def direct(n, expr):
    first_report = -expr[4]
    _, once, passes = expr[6]
    cost = once[1]
    twice_capacity = -passes[4]
    cached, recomputed = passes[5], passes[6]
    total = 0
    for x in range(first_report, n):
        twice_pairs = x * (x + 1)
        total += twice_pairs * (cached if twice_pairs <= twice_capacity else recomputed)
    return cost * total
