"""Invalid row and column counts in a tile order.

Reversing the endpoints of a measurement can give a negative count.
Including an extra endpoint can push a count over the limit. Even an
empty strip along the other axis must leave the bad dimension visible.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**15
    price = rng.randint(15, 90)
    span = rng.randint(8, 64)
    grid = "sum(price for x in range(n) for y in range(h)"

    # Only one dimension is invalid. Test each axis in both positions.
    for condition, other, low, high in (
        ("", 0, -1, limit + 1),
        (" if x < y", 1, -span, limit + span),
        (" if x == y", span, -limit, limit + 1),
        (" if x >= y and x + y < 20", limit, -1, 2 * limit),
    ):
        source = grid + condition + ")"
        for bad in (low, high):
            yield source, {"n": bad, "h": other, "price": price}
            yield source, {"n": other, "h": bad, "price": price}

    # A single strip also needs a nonnegative length.
    for source, length in (
        ("sum(price for x in range(n))", -1),
        ("sum(price for x in range(n) if x < 12)", -span),
        ("sum(price if x < 10 else price - 2 for x in range(n))", -limit),
        ("sum(price * ((x + 3)//4) for x in range(n))", 1 - span),
    ):
        yield source, {"n": length, "price": price}
