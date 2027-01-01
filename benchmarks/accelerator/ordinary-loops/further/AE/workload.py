"""Quote primer application for one rectangular rug of each catalogue size.

Both dimensions grow in fixed centimetre steps. The shop brushes primer onto
small rugs and uses a roller above its area limit. The roller has a lower
price per square centimetre and a loading fee per rug. All charges use
hundredths of a cent so each square centimetre can be billed exactly.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    width = rng.randrange(45, 91, 5)
    length = rng.randrange(95, 161, 5)
    widen = rng.randint(1, 2)
    extend = rng.randint(2, 4)
    brush_rate = rng.randint(9, 15)
    roll_rate = rng.randint(4, 8)
    loading = rng.randint(6, 16) * 2500

    # Put the cutoff in the middle third, sometimes exactly on a rug size.
    low = max(1, (n + 2) // 3)
    last = rng.randint(low, max(low, 2 * n // 3)) - 1
    limit = (width + last * widen) * (length + last * extend)
    if rng.randrange(2):
        following = (width + (last + 1) * widen) * (length + (last + 1) * extend)
        limit = rng.randrange(limit, following)
    return n, width, length, widen, extend, min(limit, 10**15), brush_rate, roll_rate, loading


def total(rugs, width, length, widen, extend, limit, brush_rate, roll_rate, loading):
    quote = 0
    for size in range(rugs):
        area = (width + size * widen) * (length + size * extend)
        if area <= limit:
            quote += brush_rate * area
        else:
            quote += roll_rate * area + loading
    return quote


def check(rugs, width, length, widen, extend, limit, brush_rate, roll_rate, loading):
    # Each new size adds two strips and a corner. The strips grow by the
    # same amount each time. Bill each service once for its combined area.
    area = width * length
    corner = widen * extend
    gain = width * extend + length * widen + corner
    brushed = rolled = loads = 0
    for _ in range(rugs):
        if area > limit:
            rolled += area
            loads += 1
        else:
            brushed += area
        area += gain
        gain += 2 * corner
    return brushed * brush_rate + rolled * roll_rate + loads * loading
