"""Total litres used by a laundry over n rounds of washing.

Each active washer starts one load per round. Extra washers open for a
rush. A run of towels begins during the rush and needs an extra rinse.
"""

import random


def _window(start, stop, inside, outside):
    # (x - start) * (x - last) is nonpositive from start through last.
    last = stop - 1
    return ("if", "<=", 1, -start - last, start * last, inside, outside)


def generate(seed, n):
    rng = random.Random(seed)
    open_extra, towels, close_extra, sheets = sorted(rng.sample(range(1, n), 4))
    normal = rng.randint(2, 7)
    peak = normal + rng.randint(1, 4)
    litres = rng.randint(40, 65)
    rinse = rng.randint(8, 18)
    washers = _window(open_extra, close_extra, peak, normal)
    per_load = _window(towels, sheets, litres + rinse, litres)
    return n, ("*", washers, per_load)


def direct(n, expr):
    _, washers, per_load = expr
    _, _, _, b, c, peak, normal = washers
    _, _, _, e, f, towel_litres, sheet_litres = per_load
    total = 0
    for batch in range(n):
        square = batch * batch
        loads = peak if square + b * batch + c <= 0 else normal
        litres = towel_litres if square + e * batch + f <= 0 else sheet_litres
        total += loads * litres
    return total
