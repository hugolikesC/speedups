"""Count ways to display two different featured products in a showroom.

There is one layout for each mix of x + 1 narrow racks and y + 1 wide
racks. It must fit the floor budget in square decimeters and hold all stock,
including the two featured items. Count the ways to place those items in
distinct numbered slots across the feasible layouts.
"""

from random import Random


_SOURCE = (
    "sum((sn * (x + 1) + sw * (y + 1)) * (sn * (x + 1) + sw * (y + 1) - 1) "
    "for x in range(n) for y in range(h) "
    "if an * (x + 1) + aw * (y + 1) <= floor "
    "and sn * (x + 1) + sw * (y + 1) >= stock)"
)


def generate(seed, n, h):
    rng = Random(seed)
    # Slot counts and occupied areas for the narrow and wide models.
    sn = 2 * rng.randint(3, 5)
    sw = 4 * rng.randint(3, 5)
    an = 4 * rng.randint(6, 8)
    aw = 5 * rng.randint(10, 12)

    # Size the showroom for a reference mix near the middle of each range.
    # This mix fits exactly and has enough slots whenever both models exist.
    narrow = max(1, (n + 1) // 2)
    wide = max(1, (h + 1) // 2)
    floor = an * narrow + aw * wide
    stock = (sn * narrow + sw * wide) * rng.randint(7, 9) // 10
    return _SOURCE, {
        "n": n, "h": h, "sn": sn, "sw": sw,
        "an": an, "aw": aw, "floor": floor, "stock": stock,
    }


def direct(params):
    if not params["n"] or not params["h"]:
        return 0
    total = 0
    for narrow in range(1, params["n"] + 1):
        free = params["floor"] - narrow * params["an"]
        a = narrow * params["sn"]
        for wide in range(1, params["h"] + 1):
            if wide * params["aw"] > free:
                break
            b = wide * params["sw"]
            if a + b < params["stock"]:
                continue
            # Both items on one model, or one on each in either order.
            total += a * (a - 1) + b * (b - 1) + 2 * a * b
    return total
