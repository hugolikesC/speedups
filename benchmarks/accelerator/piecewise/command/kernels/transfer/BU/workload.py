"""Road patching material and extra delivery charges in cents.

The depot supplies a routine number of bags each shift. A resurfacing crew
adds a burst of demand that takes twice as long to fall as it takes to rise.
"""

from random import Random


def _index(x):
    # Split distant shift numbers into bounded integer leaves.
    if x <= 1_000_000:
        return x
    high, low = divmod(x, 1_000_000)
    return ("+", ("*", _index(high), 1_000_000), low)


def generate(seed, n):
    rng = Random(seed)
    rise = rng.randint(2, min(6, (n - 1) // 3))
    peak = rng.randint(rise, n - 1 - 2 * rise)
    scale = rng.randint(1, 3)
    base = rng.randint(8, 24)
    cents = 25 * rng.randint(32, 72)
    fee = 1000 * rng.randint(6, 16)

    # The extra bags drop by four times as much per squared shift
    # before the peak. Both ends of the campaign meet routine demand.
    height = 4 * scale * rise * rise
    offset = ("-", "x", _index(peak))
    curvature = ("if", "<", 0, 1, -peak, 4 * scale, scale)
    drop = ("*", curvature, ("*", offset, offset))

    def window(r, amount):
        left, right = peak - r, peak + 2 * r
        return ("if", "<", 1, -left - right, left * right, amount, 0)

    extra = window(rise, ("-", height, drop))
    materials = ("*", cents, ("+", base, extra))

    # One load fits base + height - 4*scale*r*r bags. This exceeds
    # half the peak demand. Equality still needs only the first trip.
    r = rng.randint(1, 2 * rise // 3)
    return n, ("+", materials, window(r, fee))


def direct(n, expr):
    _, materials, delivery = expr
    _, cents, quantities = materials
    _, base, extra = quantities
    _, height, drop = extra[5]
    curve = drop[1]
    peak, scale = -curve[4], curve[6]
    # The delivery window's endpoints add to 2*peak + r.
    r = -delivery[3] - 2 * peak
    capacity = base + height - 4 * scale * r * r
    total = 0
    for shift in range(n):
        distance = shift - peak
        if distance < 0:
            distance *= 2
        bags = base + max(0, height - scale * distance * distance)
        total += cents * bags
        if bags > capacity:
            total += delivery[5]
    return total
