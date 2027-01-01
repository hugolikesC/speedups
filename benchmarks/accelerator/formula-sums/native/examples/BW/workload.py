"""Sum seat distances from the stage over feasible theatre layouts.

After a clear gap, each layout has x + 1 narrow front sections followed by
y + 1 wider rear sections. Each section occupies two metres of depth. Use
its centre for every seat in it. Layouts must fit the floor, accommodate
tickets sold and respect the house seat limit. The total in seat-metres is
the numerator for mean viewing distance across all seats in all layouts.
"""

from random import Random


_SOURCE = (
    "sum(small * (x + 1) * (gap + x + 1) + large * (y + 1) * (gap + 2 * x + y + 3) "
    "for x in range(n) for y in range(h) "
    "if gap + 2 * (x + y + 2) <= depth "
    "and small * (x + 1) + large * (y + 1) >= sold "
    "and small * (x + 1) + large * (y + 1) <= cap)"
)


def generate(seed, n, h):
    rng = Random(seed)
    small = 2 * rng.randint(4, 8)
    large = 2 * rng.randint(9, 13)
    gap = rng.randint(1, 4)
    front = max(0, n - 1)
    rear = max(0, h - 1)
    # Reserve one section of each size. Sell seats for a third of the
    # remaining inventory and allow room for a larger staging plan.
    percent = rng.randint(55, 75)
    sold = small * (1 + front // 3) + large * (1 + rear // 3)
    depth = gap + 4 + 2 * ((front + rear) * percent // 100)
    cap = small + large + (front * small + rear * large) * percent // 100
    return _SOURCE, {
        "n": n, "h": h, "small": small, "large": large,
        "gap": gap, "depth": depth, "sold": sold, "cap": cap,
    }


def direct(params):
    # For equally spaced sections, the average distance in each zone
    # is the midpoint between its near and far edges.
    start = params["gap"]
    total = 0
    for x in range(params["n"]):
        split = start + 2 * (x + 1)
        front = params["small"] * (x + 1)
        for y in range(params["h"]):
            end = split + 2 * (y + 1)
            rear = params["large"] * (y + 1)
            if end > params["depth"]:
                continue
            if params["sold"] <= front + rear <= params["cap"]:
                total += (front * (start + split) + rear * (split + end)) // 2
    return total
