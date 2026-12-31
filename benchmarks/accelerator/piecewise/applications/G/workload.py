"""Synthetic kiln campaign allowances in watt-hours."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    warm = rng.randint(120, 200) * 100
    cold = warm + rng.randint(65, 95) * 100
    light = rng.randint(3, 6)
    full = light + rng.randint(2, 5)
    original = rng.randint(85, 145) * 10
    replacement = original - rng.randint(10, 25) * 10

    # The load envelope is 4*x*(span-x)/span**2. Round the threshold
    # upward so an integer comparison includes equality exactly.
    span = max(1, n - 1)
    cutoff = rng.choice((7, 9, 12, 15))
    threshold = (cutoff * span * span + 15) // 16
    change = (rng.randint(3, 7) * n + 9) // 10

    chamber = ("if", "==", 0, 1, 0, cold, warm)
    shelves = ("if", ">=", -4, 4 * span, -threshold, full, light)
    per_shelf = ("if", "<", 0, 1, -change, original, replacement)
    return n, ("+", chamber, ("*", shelves, per_shelf))


def direct(n, expr):
    """Sum this specific allowance schedule with a single pass over batches."""
    if not n:
        return 0
    _, chamber, load = expr
    _, shelves, per_shelf = load
    _, _, _, _, _, cold, warm = chamber
    _, _, a, b, c, full, light = shelves
    _, _, _, _, negative_change, original, replacement = per_shelf
    threshold = -c
    change = -negative_change

    total = cold + (n - 1) * warm
    for x in range(n):
        count = full if x * (a * x + b) >= threshold else light
        total += count * (original if x < change else replacement)
    return total
