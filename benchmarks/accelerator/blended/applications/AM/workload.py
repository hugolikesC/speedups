"""Budget machine stop seconds for independent orders of one through n trays.

Each order starts with the same partly used cutting insert. Every insert
change includes gauging the first part made with the new edge. Larger orders
also require a final sample and some contracts add a midway inspection.
Once the staged spares run out, the tool room delivers all remaining inserts
in one trip and the operator sets each of those inserts individually.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    tray = rng.choice((8, 10, 12, 15, 16, 20, 24))
    life = rng.choice((60, 75, 90, 100, 125, 160, 180, 220))
    used = tray * rng.randint(1, (life - 1) // tray)
    # The last part may consume the edge exactly without requiring a swap.
    intercept = used + tray - 1

    first_check = rng.randint(35, 80)
    swap_and_check = rng.randint(75, 155)
    basic = ("+", first_check, ("*", "y", swap_and_check))

    final_at = rng.randint(5, 15)
    final = ("if", "x", ">=", 0, 1, 1 - final_at, rng.randint(45, 95), 0)
    midway = 0
    if rng.randrange(2):
        extra_at = final_at + rng.randint(5, 14)
        midway = ("if", "x", ">=", 0, 1, 1 - extra_at, rng.randint(60, 125), 0)

    staged = rng.randint(2, 6)
    delivery = rng.randint(120, 300)
    setting = rng.randint(18, 40)
    delay = ("+", delivery, ("*", setting, ("-", "y", staged)))
    supply = ("if", "y", ">", 0, 1, -staged, delay, 0)
    stops = ("+", ("+", basic, ("+", final, midway)), supply)
    return n, tray, intercept, life, stops


def direct(n, a, b, d, expr):
    """Count the inserts needed beyond the remaining life of the first one."""
    _, (_, basic, (_, final, midway)), supply = expr
    _, first_check, (_, _, swap_and_check) = basic
    _, delivery, (_, setting, (_, _, staged)) = supply[6]
    final_at = 1 - final[5]
    extra_at = 1 - midway[5] if midway else None

    remaining = d - (b + 1 - a)
    total = 0
    for x in range(n):
        trays = x + 1
        excess = trays * a - remaining
        changes = 0
        if excess > 0:
            full, partial = divmod(excess, d)
            changes = full + (partial != 0)
        seconds = first_check + changes * swap_and_check
        if trays >= final_at:
            seconds += final[6]
        if extra_at is not None and trays >= extra_at:
            seconds += midway[6]
        if changes > staged:
            seconds += delivery + (changes - staged) * setting
        total += seconds
    return total
