"""Signed registration error across possible placements of two artwork layers.

Line art and its colour mask can each slide right from a reference edge
in ticks of one sixteenth of a pixel. The offsets are x for the lines and
y for the mask. Their midpoint must fall in a crop strip. Its bounds are
specified in half ticks, so the midpoint coordinate in those units is x+y.

The design allows the lines to lag or lead the mask by different amounts.
An artist's signed target accounts for a deliberate shift in the print.
Sum the cubes of the remaining errors in ticks across admissible proofs.
This gives large errors more weight while retaining their direction.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    lines = max(n - 1, 0)
    masks = max(h - 1, 0)
    travel = lines + masks
    first = travel * rng.randint(11, 17) // 100
    stop = 1 + travel * rng.randint(43, 48) // 100
    lag = masks * rng.randint(29, 34) // 100
    lead = lines * rng.randint(36, 44) // 100
    target = rng.choice((-5, -3, -2, -1, 1, 2, 3, 5))
    source = ("sum((x - y - target)**3 for x in range(n) for y in range(h) "
              "if x + y >= first and x + y < stop and x - y >= -lag and x - y <= lead)")
    params = dict(n=n, h=h, first=first, stop=stop, lag=lag, lead=lead, target=target)
    return source, params


def direct(params):
    n, h = params["n"], params["h"]
    first, stop = params["first"], params["stop"]
    low, high = -params["lag"], params["lead"]
    target = params["target"]
    if not n or not h:
        return 0
    total = 0
    masks = range(h)
    for x in range(n):
        for y in masks:
            midpoint = x + y
            if first <= midpoint < stop:
                offset = x - y
                if low <= offset <= high:
                    error = offset - target
                    total += error * error * error
    return total
